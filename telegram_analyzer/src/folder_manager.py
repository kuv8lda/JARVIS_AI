"""
Управление папками Telegram (Folder API)
Автоматическое определение тегов на основе папок пользователя
"""
import asyncio
from typing import Dict, List, Tuple, Optional
from pyrogram import Client
from pyrogram.raw import functions, types
from loguru import logger


class TelegramFolderManager:
    """Работа с папками Telegram для автоматического тегирования"""
    
    def __init__(self, client: Client):
        self.client = client
        self._folders_cache: Dict[int, str] = {}  # folder_id -> folder_name
        self._channel_folders: Dict[str, int] = {}  # channel_username -> folder_id
    
    async def get_folders(self) -> Dict[int, str]:
        """
        Получить все папки пользователя
        Returns: {folder_id: folder_name}
        """
        try:
            # Получаем DialogFilters (папки)
            result = await self.client.invoke(
                functions.messages.GetDialogFilters()
            )
            
            folders = {}
            for filter_item in result:
                if isinstance(filter_item, types.DialogFilter):
                    folder_id = filter_item.id
                    folder_name = filter_item.title
                    folders[folder_id] = folder_name
                    logger.debug(f"Found folder: {folder_name} (ID: {folder_id})")
            
            self._folders_cache = folders
            return folders
            
        except Exception as e:
            logger.error(f"Error getting folders: {e}")
            return {}
    
    async def get_channel_folder(self, channel_username: str) -> Optional[Tuple[int, str]]:
        """
        Определить, в какой папке находится канал
        
        Args:
            channel_username: Username канала (с @ или без)
        
        Returns:
            (folder_id, folder_name) или None если не в папке
        """
        try:
            # Нормализуем username
            if not channel_username.startswith('@'):
                channel_username = '@' + channel_username
            
            # Получаем информацию о канале
            try:
                chat = await self.client.get_chat(channel_username)
                peer = await self.client.resolve_peer(chat.id)
            except Exception as e:
                logger.warning(f"Cannot resolve peer for {channel_username}: {e}")
                return None
            
            # Получаем папки
            result = await self.client.invoke(
                functions.messages.GetDialogFilters()
            )
            
            # Проверяем, в какой папке находится канал
            for filter_item in result:
                if isinstance(filter_item, types.DialogFilter):
                    folder_id = filter_item.id
                    folder_name = filter_item.title
                    
                    # Проверяем включенные чаты
                    if hasattr(filter_item, 'include_peers'):
                        for included_peer in filter_item.include_peers:
                            if self._peers_match(peer, included_peer):
                                logger.info(f"Channel {channel_username} found in folder '{folder_name}' (ID: {folder_id})")
                                return (folder_id, folder_name)
            
            logger.debug(f"Channel {channel_username} not in any folder")
            return None
            
        except Exception as e:
            logger.error(f"Error getting channel folder for {channel_username}: {e}")
            return None
    
    def _peers_match(self, peer1, peer2) -> bool:
        """Сравнить два Peer объекта"""
        # InputPeerChannel vs InputPeerChannel
        if hasattr(peer1, 'channel_id') and hasattr(peer2, 'channel_id'):
            return peer1.channel_id == peer2.channel_id
        
        # InputPeerUser vs InputPeerUser
        if hasattr(peer1, 'user_id') and hasattr(peer2, 'user_id'):
            return peer1.user_id == peer2.user_id
        
        # InputPeerChat vs InputPeerChat
        if hasattr(peer1, 'chat_id') and hasattr(peer2, 'chat_id'):
            return peer1.chat_id == peer2.chat_id
        
        return False
    
    async def sync_all_channels(self, db) -> Dict[str, str]:
        """
        Синхронизировать папки для всех каналов в БД
        
        Args:
            db: ChannelDatabase instance
        
        Returns:
            {channel_username: folder_name} - обновленные каналы
        """
        updated = {}
        
        try:
            # Получаем все активные каналы
            channels = await db.get_active_channels()
            
            if not channels:
                logger.info("No channels to sync")
                return updated
            
            logger.info(f"Syncing folders for {len(channels)} channels...")
            
            for channel_username, _, current_tags in channels:
                try:
                    folder_info = await self.get_channel_folder(channel_username)
                    
                    if folder_info:
                        folder_id, folder_name = folder_info
                        # Используем имя папки как тег
                        await db.update_channel_tags(channel_username, folder_name)
                        updated[channel_username] = folder_name
                        logger.info(f"Updated {channel_username}: folder '{folder_name}'")
                    else:
                        # Канал не в папке - можно оставить старые теги или очистить
                        if current_tags:
                            logger.debug(f"{channel_username} not in folder, keeping manual tags: {current_tags}")
                        else:
                            logger.debug(f"{channel_username} not in folder and no tags")
                    
                    # Небольшая задержка между запросами
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    logger.error(f"Error syncing {channel_username}: {e}")
                    continue
            
            logger.info(f"Folder sync complete: {len(updated)} channels updated")
            return updated
            
        except Exception as e:
            logger.error(f"Error in sync_all_channels: {e}")
            return updated
    
    async def _update_dialogs_cache(self):
        """
        Обновляет кэш диалогов для корректного резолва peer ID
        ИСПРАВЛЕНИЕ: После удаления session бот теряет информацию о каналах
        """
        try:
            logger.info("🔄 Updating dialogs cache...")
            # Получаем ВСЕ диалоги без ограничения (обновляет внутренний кэш Pyrogram)
            dialogs = []
            async for dialog in self.client.get_dialogs():
                dialogs.append(dialog)
            logger.info(f"✅ Dialogs cache updated: {len(dialogs)} dialogs")
            
            # Дополнительно пытаемся резолвить каналы напрямую из folders
            try:
                folders = await self.client.invoke(functions.messages.GetDialogFilters())
                for folder in folders:
                    if hasattr(folder, 'filter') and hasattr(folder.filter, 'include_peers'):
                        for peer in folder.filter.include_peers:
                            try:
                                # Принудительно резолвим peer для обновления кэша
                                await self.client.resolve_peer(peer.channel_id if hasattr(peer, 'channel_id') else peer.user_id if hasattr(peer, 'user_id') else peer.chat_id)
                            except Exception:
                                pass  # Игнорируем ошибки резолва
                logger.info("✅ Additional peer resolution completed")
            except Exception as e:
                logger.warning(f"Could not resolve peers from folders: {e}")
        except Exception as e:
            logger.warning(f"Failed to update dialogs cache: {e}")
    
    async def get_channels_by_folder(self, folder_name: Optional[str] = None) -> List[str]:
        """
        Получить список каналов из определенной папки
        
        Args:
            folder_name: Имя папки или None для всех папок
        
        Returns:
            Список usernames каналов
        """
        try:
            # ИСПРАВЛЕНИЕ JRVS-038: Обновляем кэш диалогов перед чтением
            await self._update_dialogs_cache()
            
            result = await self.client.invoke(
                functions.messages.GetDialogFilters()
            )
            
            channel_usernames = []
            
            for filter_item in result:
                if isinstance(filter_item, types.DialogFilter):
                    # Если указана папка - проверяем имя
                    if folder_name and filter_item.title.lower() != folder_name.lower():
                        continue
                    
                    logger.info(f"Processing folder: {filter_item.title}, looking for '{folder_name}'")
                    
                    # Получаем каналы из папки
                    if hasattr(filter_item, 'include_peers'):
                        logger.info(f"Found {len(filter_item.include_peers)} peers in folder '{filter_item.title}'")
                        
                        for peer in filter_item.include_peers:
                            try:
                                # Определяем тип peer
                                if hasattr(peer, 'user_id'):
                                    # InputPeerUser - пропускаем, нам нужны только каналы
                                    logger.debug(f"Skipping user peer")
                                    continue
                                
                                # Для каналов пробуем несколько способов
                                if hasattr(peer, 'channel_id'):
                                    channel_id = peer.channel_id
                                    username_found = False
                                    
                                    logger.debug(f"🔍 Trying to resolve channel_id={channel_id}")
                                    
                                    # Telegram хранит каналы в формате -100{channel_id}
                                    # Пробуем разные форматы
                                    id_formats = [
                                        int(f"-100{channel_id}"),  # Стандартный формат Telegram
                                        -1000000000000 - channel_id,  # Альтернативный расчёт
                                        channel_id,  # Оригинальный ID
                                    ]
                                    
                                    # Сначала пробуем resolve_peer напрямую
                                    try:
                                        resolved = await self.client.resolve_peer(channel_id)
                                        if resolved:
                                            try:
                                                chat = await self.client.get_chat(channel_id)
                                                chat_type = getattr(chat, 'type', None)
                                                if chat_type and str(chat_type) not in ['ChatType.CHANNEL', 'ChatType.SUPERGROUP']:
                                                    logger.debug(f"Skipping {channel_id}: not a channel (type: {chat_type})")
                                                    username_found = True
                                                else:
                                                    if hasattr(chat, 'username') and chat.username:
                                                        username = '@' + chat.username
                                                        channel_usernames.append(username)
                                                        logger.info(f"✅ Resolved {channel_id} -> {username} (via resolve_peer)")
                                                        username_found = True
                                                    elif chat:
                                                        title = getattr(chat, 'title', 'Unknown')
                                                        channel_usernames.append(str(channel_id))
                                                        logger.info(f"✅ Resolved {channel_id} -> {title} (via resolve_peer, no username)")
                                                        username_found = True
                                            except Exception:
                                                pass
                                    except Exception:
                                        pass
                                    
                                    # Если resolve_peer не сработал, пробуем разные форматы ID
                                    if not username_found:
                                        for test_id in id_formats:
                                            try:
                                                chat = await self.client.get_chat(test_id)
                                                
                                                # Проверяем что это именно канал (не группа, не бот)
                                                chat_type = getattr(chat, 'type', None)
                                                if chat_type and str(chat_type) not in ['ChatType.CHANNEL', 'ChatType.SUPERGROUP']:
                                                    logger.debug(f"Skipping {channel_id}: not a channel (type: {chat_type})")
                                                    username_found = True  # Помечаем как обработанный чтобы не показывать ошибку
                                                    break
                                                
                                                if chat and hasattr(chat, 'username') and chat.username:
                                                    username = '@' + chat.username
                                                    channel_usernames.append(username)
                                                    logger.info(f"✅ Resolved {channel_id} -> {username} (using ID format: {test_id})")
                                                    username_found = True
                                                    break
                                                elif chat:
                                                    # Канал найден но без username - используем ID
                                                    title = getattr(chat, 'title', 'Unknown')
                                                    channel_usernames.append(str(test_id))
                                                    logger.info(f"✅ Resolved {channel_id} -> {title} (using ID: {test_id}, no username)")
                                                    username_found = True
                                                    break
                                            except Exception as e:
                                                error_msg = str(e).lower()
                                                logger.debug(f"ID format {test_id} failed: {type(e).__name__}: {str(e)[:100]}")
                                                
                                                # ⚠️ НЕ прерываем цикл при peer_id_invalid — пробуем другие форматы!
                                                # Только если ВСЕ форматы не сработали, тогда считаем peer недоступным
                                                if 'peer_id_invalid' in error_msg or 'chat not found' in error_msg:
                                                    logger.debug(f"  → peer_id_invalid for {test_id}, trying next format...")
                                                
                                                continue  # Пробуем следующий формат ID
                                    
                                    if not username_found:
                                        # ✅ JRVS-034: Детальное логирование пропущенных peer
                                        logger.warning(f"⚠️ Could not resolve channel_id={channel_id}")
                                        logger.warning(f"   Tried ID formats: {id_formats}")
                                        logger.warning(f"   This peer is likely:")
                                        logger.warning(f"     - A bot (not a channel)")
                                        logger.warning(f"     - A private chat")
                                        logger.warning(f"     - A restricted/deleted channel")
                                        logger.warning(f"     - Access denied due to privacy settings")
                                    
                                elif hasattr(peer, 'chat_id'):
                                    # InputPeerChat - обычная группа
                                    try:
                                        chat = await self.client.get_chat(-peer.chat_id)
                                        if chat.username:
                                            username = '@' + chat.username
                                            channel_usernames.append(username)
                                            logger.debug(f"✅ Added chat: {username}")
                                    except Exception as e:
                                        logger.debug(f"Cannot get chat info: {e}")
                                else:
                                    logger.debug(f"Unknown peer type: {type(peer)}")
                                    continue
                                        
                            except Exception as e:
                                logger.warning(f"Error processing peer {type(peer).__name__}: {e}")
                                continue
                    
                    # Если нашли нужную папку - выходим
                    if folder_name and filter_item.title.lower() == folder_name.lower():
                        break
            
            unique_channels = list(set(channel_usernames))  # Убираем дубликаты
            logger.info(f"Found {len(unique_channels)} unique channels in folder '{folder_name}': {unique_channels}")
            return unique_channels
            
        except Exception as e:
            logger.error(f"Error getting channels by folder '{folder_name}': {e}", exc_info=True)
            return []
    
    async def list_folders_with_stats(self) -> List[Dict]:
        """
        Получить список папок со статистикой
        
        Returns:
            [{"id": int, "name": str, "count": int}, ...]
        """
        try:
            result = await self.client.invoke(
                functions.messages.GetDialogFilters()
            )
            
            folders_stats = []
            
            logger.debug(f"GetDialogFilters returned {len(result)} items")
            
            for filter_item in result:
                logger.debug(f"Filter type: {type(filter_item).__name__}")
                
                if isinstance(filter_item, types.DialogFilter):
                    folder_id = filter_item.id
                    folder_name = filter_item.title
                    
                    # Считаем каналы в папке
                    channel_count = 0
                    if hasattr(filter_item, 'include_peers'):
                        for peer in filter_item.include_peers:
                            if hasattr(peer, 'channel_id'):
                                channel_count += 1
                    
                    logger.info(f"Found folder: {folder_name} (ID: {folder_id}, channels: {channel_count})")
                    
                    folders_stats.append({
                        "id": folder_id,
                        "name": folder_name,
                        "count": channel_count
                    })
                elif isinstance(filter_item, types.DialogFilterDefault):
                    # Это папка "Все чаты" - пропускаем
                    logger.debug(f"Skipping DialogFilterDefault")
                else:
                    logger.warning(f"Unknown filter type: {type(filter_item)}")
            
            logger.info(f"Total folders found: {len(folders_stats)}")
            return folders_stats
            
        except Exception as e:
            logger.error(f"Error listing folders: {e}", exc_info=True)
            return []
