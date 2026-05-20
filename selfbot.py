import discord
import asyncio
import logging

logger = logging.getLogger(__name__)


class VoiceSelfBot(discord.Client):
    """
    Self-bot giữ 1 Discord user account online trong voice channel.
    Dùng change_voice_state() thay vì connect() để bypass DAVE/E2EE (error 4017).
    Tự động reconnect khi bị disconnect hoặc bị kick khỏi voice.

    Hỗ trợ:
    - Nhiều voice channel (khác guild)
    - Status / activity riêng cho mỗi account
    """

    def __init__(self, token: str, channel_ids: list[int], index: int, settings: dict, **kwargs):
        # discord.py-self (user account) does not use Intents — omit them
        super().__init__(**kwargs)

        self._token = token
        self.channel_ids = channel_ids
        self.index = index
        self._settings = settings  # renamed: Client.settings is a built-in property
        self._joined_channels: set[int] = set()  # track which channels we're in

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _label(self) -> str:
        name = str(self.user) if self.user else f"Account#{self.index + 1}"
        return f"[{name}]"

    async def _join_channel(self, channel_id: int):
        """
        Gửi gateway opcode 4 (VOICE_STATE_UPDATE) để xuất hiện trong 1 voice channel.
        Không thiết lập voice WebSocket → tránh hoàn toàn lỗi DAVE/E2EE 4017.
        """
        ch = self.get_channel(channel_id)
        if not isinstance(ch, discord.VoiceChannel):
            logger.warning("%s Không tìm thấy voice channel id=%s", self._label(), channel_id)
            return

        try:
            await ch.guild.change_voice_state(
                channel=ch,
                self_mute=self._settings.get("self_mute", False),
                self_deaf=self._settings.get("self_deaf", False),
            )
            self._joined_channels.add(channel_id)
            logger.info("%s ✅ Đã vào voice channel: %s (guild: %s)", self._label(), ch.name, ch.guild.name)
        except Exception as exc:
            logger.error("%s ❌ Lỗi khi join voice channel %s: %s", self._label(), channel_id, exc)

    async def _join_all_channels(self):
        """Join tất cả channel đã cấu hình. Log cảnh báo nếu trùng guild."""
        guild_map: dict[int, list[int]] = {}  # guild_id -> [channel_ids]
        for cid in self.channel_ids:
            ch = self.get_channel(cid)
            if ch and isinstance(ch, discord.VoiceChannel):
                guild_map.setdefault(ch.guild.id, []).append(cid)

        # Cảnh báo nếu nhiều channel cùng 1 guild
        for guild_id, cids in guild_map.items():
            if len(cids) > 1:
                guild = self.get_guild(guild_id)
                guild_name = guild.name if guild else guild_id
                logger.warning(
                    "%s ⚠️  %d channel cùng guild '%s' — chỉ channel cuối sẽ hoạt động: %s",
                    self._label(), len(cids), guild_name, cids,
                )

        for cid in self.channel_ids:
            await self._join_channel(cid)

    async def _leave_all_channels(self):
        """Rời tất cả voice channel."""
        for guild in self.guilds:
            try:
                await guild.change_voice_state(channel=None)
            except Exception:
                pass
        self._joined_channels.clear()

    async def _set_presence(self):
        """Set status và activity riêng cho account này."""
        activity_type_map = {
            "listening": discord.ActivityType.listening,
            "playing":   discord.ActivityType.playing,
            "watching":  discord.ActivityType.watching,
            "streaming": discord.ActivityType.streaming,
        }
        status_map = {
            "online":    discord.Status.online,
            "idle":      discord.Status.idle,
            "dnd":       discord.Status.dnd,
            "invisible": discord.Status.invisible,
        }

        activity = discord.Activity(
            type=activity_type_map.get(
                self._settings.get("activity_type", "listening"),
                discord.ActivityType.listening,
            ),
            name=self._settings.get("activity_name", "lofi"),
        )
        status = status_map.get(
            self._settings.get("status", "online"),
            discord.Status.online,
        )

        await self.change_presence(status=status, activity=activity)
        logger.info(
            "%s 🎨 Presence: status=%s, activity=%s '%s'",
            self._label(),
            self._settings.get("status", "online"),
            self._settings.get("activity_type", "listening"),
            self._settings.get("activity_name", "lofi"),
        )

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    async def on_ready(self):
        logger.info("%s 🟢 Online", self._label())
        await self._set_presence()
        await self._join_all_channels()

    async def on_disconnect(self):
        logger.warning("%s ⚠️  Mất kết nối gateway", self._label())
        self._joined_channels.clear()

    async def on_resumed(self):
        logger.info("%s 🔄 Đã resume session — rejoin voice", self._label())
        await self._join_all_channels()

    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        """Tự join lại nếu bị kick khỏi voice channel."""
        if member.id != self.user.id:
            return

        # Bị kick (trước đó ở voice, bây giờ không còn)
        if before.channel is not None and after.channel is None:
            kicked_channel_id = before.channel.id

            # Chỉ rejoin nếu channel đó nằm trong config
            if kicked_channel_id not in self.channel_ids:
                return

            delay = self._settings.get("reconnect_delay_seconds", 5)
            logger.warning(
                "%s 🔇 Bị kick khỏi voice '%s' — thử lại sau %ss...",
                self._label(), before.channel.name, delay,
            )
            self._joined_channels.discard(kicked_channel_id)
            await asyncio.sleep(delay)
            await self._join_channel(kicked_channel_id)

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    async def start_with_delay(self, delay: float = 0.0):
        if delay > 0:
            await asyncio.sleep(delay)
        await self.start(self._token)
