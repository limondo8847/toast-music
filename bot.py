import nacl
import discord
from discord.ext import commands
import yt_dlp
import aiohttp
import asyncio
import bisect
import re
import time
import unicodedata
import os
import atexit
import shutil
import socket
import subprocess
from urllib.parse import urlparse
from dotenv import load_dotenv
import math

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

client = discord.Client(intents=intents)

bot = commands.Bot(command_prefix='t!', intents=intents)
bot.remove_command('help')

BGUTIL_BASE_URL = os.getenv('BGUTIL_BASE_URL', 'http://127.0.0.1:4416')
bgutil_process = None

def find_deno_path():
    # systemd 等で ~/.deno/bin が PATH に含まれない環境にも対応する
    candidates = [
        shutil.which('deno'),
        os.path.expanduser('~/.deno/bin/deno'),
        '/usr/local/bin/deno',
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None

def find_bgutil_server_home():
    candidates = [
        os.getenv('BGUTIL_SERVER_HOME'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bgutil-ytdlp-pot-provider', 'server'),
        os.path.expanduser('~/bgutil-ytdlp-pot-provider/server'),
    ]
    for path in candidates:
        if path and os.path.isdir(path):
            return os.path.abspath(path)
    return None

def ensure_bgutil_server():
    global bgutil_process
    parsed = urlparse(BGUTIL_BASE_URL)
    host = parsed.hostname or '127.0.0.1'
    port = parsed.port or 4416

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        if sock.connect_ex((host, port)) == 0:
            return

    deno_path = find_deno_path()
    server_home = find_bgutil_server_home()
    if not deno_path or not server_home:
        return

    main_ts = os.path.join(server_home, 'src', 'main.ts')
    node_modules = os.path.join(server_home, 'node_modules')
    if not os.path.isfile(main_ts) or not os.path.isdir(node_modules):
        return

    try:
        bgutil_process = subprocess.Popen(
            [
                deno_path, 'run',
                '--allow-env', '--allow-net',
                '--allow-ffi=.', '--allow-read=.',
                '../src/main.ts',
                '--host', host, '--port', str(port),
            ],
            cwd=node_modules,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        atexit.register(lambda: bgutil_process.terminate() if bgutil_process and bgutil_process.poll() is None else None)
    except OSError as e:
        print(f'Failed to start bgutil server: {e}')

deno_path = find_deno_path()
bgutil_server_home = find_bgutil_server_home()
extractor_args = {
    'youtube': {
        'player_client': ['mweb', 'web', 'tv'],
    },
    'youtubepot-bgutilhttp': {
        'base_url': [BGUTIL_BASE_URL],
    },
}
if bgutil_server_home:
    extractor_args['youtubepot-bgutilscript'] = {
        'server_home': [bgutil_server_home],
    }

ydl_opts = {
    'format': 'bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'cookiesfrombrowser': ('firefox',),
    'js_runtimes': {
        'deno': {'path': deno_path} if deno_path else {},
    },
    'extractor_args': extractor_args,
    'remote_components': ['ejs:github'],
}

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn -b:a 128k -bufsize 3000k -threads 1 -filter:a "volume=0.5"'
}

def build_ffmpeg_options(song, seek_time=None):
    # YouTube 側の UA チェックやシーク用オプションを共通で組み立てる
    parts = []
    if seek_time is not None:
        parts.append(f'-ss {seek_time}')
    user_agent = song.get('user_agent')
    if user_agent:
        safe_ua = user_agent.replace('"', '')
        parts.append(f'-user_agent "{safe_ua}"')
    parts.append(ffmpeg_options['before_options'])
    return {
        'before_options': ' '.join(parts),
        'options': ffmpeg_options['options'],
    }

music_queues = {} 
current_song = {} 
timeout_tasks = {}
active_text_channel = {}  

np_messages = {}
np_views = {}
np_tasks = {}
start_times = {}
pause_times = {}
pause_durations = {}
seeking = {}

LRCLIB_USER_AGENT = 'ToastMusicBot/1.0 (https://github.com/li_mondo/toast)'
YTM_SEARCH_URL = 'https://music.youtube.com/youtubei/v1/search?prettyPrint=false'
YTM_SONGS_PARAMS = 'EgWKAQIIAWoMEAMQBBAJEAoQBRAV'
LRC_LINE_RE = re.compile(r'\[(\d+):(\d+(?:\.\d+)?)\]')
DURATION_TOKEN_RE = re.compile(r'^\d+:\d{2}(?::\d{2})?$')
TITLE_NOISE_RE = re.compile(
    r'[\(\[（【][^)\]）】]*(?:official|mv|music\s*video|lyric|audio|ver\.?|version|feat\.?|ft\.?|公式|歌詞|full|short|live)[^)\]）】]*[\)\]）】]',
    re.IGNORECASE,
)

def format_time(seconds):
    if seconds is None: return "∞"
    seconds = int(seconds)
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"

def normalize_text(text):
    return unicodedata.normalize('NFKC', text or '').lower()

def clean_track_title(title):
    cleaned = TITLE_NOISE_RE.sub('', title or '').strip()
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' -–—|｜/／')
    return cleaned or (title or '').strip()

def upgrade_ytm_thumbnail(url):
    if not url:
        return None
    return re.sub(r'=w\d+-h\d+[^&]*$', '=w544-h544-l90-rj', url)

def is_valid_http_url(url):
    return isinstance(url, str) and url.startswith(('http://', 'https://'))

async def search_youtube_music_song(query):
    """YouTube Music の曲(Songs)フィルタで検索し、MV ではなく公式音源を優先取得する"""
    payload = {
        'context': {
            'client': {
                'clientName': 'WEB_REMIX',
                'clientVersion': '1.20260707.12.00',
                'hl': 'ja',
                'gl': 'JP',
            }
        },
        'query': query,
        'params': YTM_SONGS_PARAMS,
    }
    headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
        'Origin': 'https://music.youtube.com',
        'Referer': 'https://music.youtube.com/',
    }
    try:
        timeout = aiohttp.ClientTimeout(total=6)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(YTM_SEARCH_URL, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
    except Exception as e:
        print(f'YTM search error: {e}')
        return None

    items = []
    def walk(obj):
        if isinstance(obj, dict):
            if 'musicResponsiveListItemRenderer' in obj:
                items.append(obj['musicResponsiveListItemRenderer'])
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)
    walk(data)

    query_tokens = [
        t for t in re.split(r'[\s\-_/・,、　]+', normalize_text(query))
        if len(t) >= 2 or (len(t) == 1 and ord(t) > 127)
    ]

    for item in items[:5]:
        video_id = item.get('playlistItemData', {}).get('videoId')
        if not video_id:
            continue

        flex_cols = item.get('flexColumns', [])
        col_texts = []
        for col in flex_cols:
            runs = col.get('musicResponsiveListItemFlexColumnRenderer', {}).get('text', {}).get('runs', [])
            col_texts.append(''.join(r.get('text', '') for r in runs).strip())

        track_name = col_texts[0] if len(col_texts) >= 1 else ''
        meta_line = col_texts[1] if len(col_texts) >= 2 else ''
        parts = [p.strip() for p in meta_line.split('•') if p.strip()]
        if parts and DURATION_TOKEN_RE.match(parts[-1]):
            parts = parts[:-1]

        artist_name = parts[0] if len(parts) >= 1 else ''
        album_name = parts[1] if len(parts) >= 2 else ''

        haystack = normalize_text(f'{track_name} {artist_name} {album_name}')
        if query_tokens and not any(tok in haystack for tok in query_tokens):
            continue

        thumbs = (
            item.get('thumbnail', {})
            .get('musicThumbnailRenderer', {})
            .get('thumbnail', {})
            .get('thumbnails', [])
        )
        jacket_url = upgrade_ytm_thumbnail(thumbs[-1].get('url')) if thumbs else None

        return {
            'video_id': video_id,
            'url': f'https://www.youtube.com/watch?v={video_id}',
            'track': track_name,
            'artist': artist_name,
            'album': album_name,
            'jacket_url': jacket_url,
        }

    return None

def parse_lrc(synced_lyrics):
    if not synced_lyrics:
        return []
    entries = []
    for raw_line in synced_lyrics.splitlines():
        matches = list(LRC_LINE_RE.finditer(raw_line))
        if not matches:
            continue
        text = LRC_LINE_RE.sub('', raw_line).strip()
        for m in matches:
            minutes = int(m.group(1))
            seconds = float(m.group(2))
            entries.append((minutes * 60.0 + seconds, text))
    entries.sort(key=lambda x: x[0])

    # 同一タイムスタンプに原詞とローマ字/訳詞が並ぶ LRC では原詞を優先して1行にまとめる
    deduped = []
    for ts, text in entries:
        if deduped and abs(ts - deduped[-1][0]) < 0.05:
            prev_ts, prev_text = deduped[-1]
            if not prev_text and text:
                deduped[-1] = (prev_ts, text)
            elif text and prev_text and prev_text.isascii() and not text.isascii():
                deduped[-1] = (prev_ts, text)
            continue
        deduped.append((ts, text))

    # 連続する空行（間奏）をまとめる
    compact = []
    for ts, text in deduped:
        if not text and compact and not compact[-1][1]:
            continue
        compact.append((ts, text))
    return compact

def pick_best_lrclib_match(candidates, duration):
    synced_candidates = [c for c in candidates if isinstance(c, dict) and c.get('syncedLyrics')]
    if not synced_candidates:
        return None
    if duration and duration > 0:
        def dur_diff(c):
            c_dur = c.get('duration')
            return abs(float(c_dur) - float(duration)) if c_dur is not None else 9999.0
        synced_candidates.sort(key=dur_diff)
        best = synced_candidates[0]
        if dur_diff(best) <= 20.0:
            return best['syncedLyrics']
    return synced_candidates[0]['syncedLyrics']

async def fetch_synced_lyrics(track_name, artist_name, duration=None):
    """LRCLIB から同期歌詞を取得し、パース済みリストを返す"""
    clean_track = clean_track_title(track_name)
    raw_artist = (artist_name or '').replace(' - Topic', '').strip()
    primary_artist = re.split(r'[、,&/]|(?:\s+feat\.?\s+)', raw_artist, maxsplit=1)[0].strip()

    headers = {'User-Agent': LRCLIB_USER_AGENT}
    timeout = aiohttp.ClientTimeout(total=6)

    try:
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            # 1. /api/get で完全一致検索
            if clean_track and primary_artist:
                for artist_cand in dict.fromkeys([raw_artist, primary_artist]):
                    params = {'track_name': clean_track, 'artist_name': artist_cand}
                    if duration and duration > 0:
                        params['duration'] = str(int(round(duration)))
                    async with session.get('https://lrclib.net/api/get', params=params) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            if data.get('syncedLyrics'):
                                return parse_lrc(data['syncedLyrics'])

            # 2. /api/search で候補検索して再生時間が最も近いものを採用
            search_queries = []
            if clean_track and primary_artist:
                search_queries.append({'track_name': clean_track, 'artist_name': primary_artist})
                search_queries.append({'q': f'{clean_track} {primary_artist}'})
            if clean_track:
                search_queries.append({'q': clean_track})

            for params in search_queries:
                async with session.get('https://lrclib.net/api/search', params=params) as resp:
                    if resp.status != 200:
                        continue
                    results = await resp.json()
                    if isinstance(results, list) and results:
                        matched = pick_best_lrclib_match(results, duration)
                        if matched:
                            return parse_lrc(matched)
    except Exception as e:
        print(f'LRCLIB fetch error: {e}')

    return []

async def load_lyrics_for_song(song):
    lyrics = await fetch_synced_lyrics(
        song.get('track') or song.get('title', ''),
        song.get('artist', ''),
        song.get('duration'),
    )
    song['lyrics'] = lyrics
    song['lyrics_status'] = 'loaded' if lyrics else 'not_found'

def format_synced_lyrics(song, elapsed):
    status = song.get('lyrics_status', 'loading')
    lrc_lines = song.get('lyrics') or []

    if status == 'loading':
        return "-# 歌詞を検索中..."
    if not lrc_lines:
        return "-# 同期歌詞が見つかりませんでした"

    timestamps = [ts for ts, _ in lrc_lines]
    idx = bisect.bisect_right(timestamps, elapsed) - 1

    if idx < 0:
        lines = ["**♪ ...**"]
        for _, text in lrc_lines[:2]:
            lines.append(f"-# {text or '♪'}")
        return '\n'.join(lines)

    lines = []
    if idx - 1 >= 0:
        prev_text = lrc_lines[idx - 1][1]
        lines.append(f"-# {prev_text or '♪'}")

    cur_text = lrc_lines[idx][1]
    lines.append(f"**{cur_text or '♪'}**")

    if idx + 1 < len(lrc_lines):
        next_text = lrc_lines[idx + 1][1]
        lines.append(f"-# {next_text or '♪'}")

    return '\n'.join(lines)

async def update_presence():
    raw_ping = client.latency
    if raw_ping is None or math.isnan(raw_ping):
        ping = 0
    else:
        ping = round(raw_ping * 1000)
    await bot.change_presence(activity=discord.Game(name=f"t!help | ping: {ping}ms"))

BLOCK_STEPS = (" ", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█")
ANSI_RESET = "\u001b[0m"
ANSI_BAR_FILLED = "\u001b[1;31m"

def build_progress_bar(elapsed, duration, length=15):
    if not duration or duration <= 0:
        return "🎶 再生中..."
    total_steps = length * 8
    progress = min(max(elapsed / duration, 0), 1)
    filled = min(max(int(round(progress * total_steps)), 0), total_steps)
    full_cells, rem = divmod(filled, 8)
    if full_cells >= length:
        bar = "█" * length
    else:
        partial = BLOCK_STEPS[rem] if rem > 0 else ""
        empty_cells = length - full_cells - (1 if rem > 0 else 0)
        bar = "█" * full_cells + partial + " " * empty_cells
    return f"```ansi\n{ANSI_BAR_FILLED}{bar}{ANSI_RESET}\n```"

def format_progress_text(song, elapsed):
    duration = song.get('duration')
    elapsed_str = format_time(elapsed)
    duration_str = format_time(duration) if duration else "∞"
    bar = build_progress_bar(elapsed, duration)
    return f"⏱️ 進行状況\n{bar}\n`{elapsed_str} / {duration_str}`"

class NoticeLayoutView(discord.ui.LayoutView):
    def __init__(self, title, description, color=discord.Color.blue(), footer=None, thumbnail_url=None):
        super().__init__(timeout=None)
        header_text = f"### {title}\n{description}" if title else description
        children = []
        if is_valid_http_url(thumbnail_url):
            children.append(
                discord.ui.Section(
                    discord.ui.TextDisplay(header_text),
                    accessory=discord.ui.Thumbnail(media=thumbnail_url),
                )
            )
        else:
            children.append(discord.ui.TextDisplay(header_text))
        if footer:
            children.append(discord.ui.Separator(spacing=discord.SeparatorSpacing.small))
            children.append(discord.ui.TextDisplay(f"-# {footer}"))
        self.add_item(discord.ui.Container(*children, accent_color=color))

def make_notice_view(title, description, color=discord.Color.blue(), footer=None, thumbnail_url=None):
    return NoticeLayoutView(title, description, color=color, footer=footer, thumbnail_url=thumbnail_url)

class PlayerControlRow(discord.ui.ActionRow):
    def __init__(self, is_paused=False):
        super().__init__()
        self.pause_btn.label = "▶️" if is_paused else "⏸️"

    @discord.ui.button(label="⏪", style=discord.ButtonStyle.secondary, custom_id="btn_rew")
    async def rew_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        ctx = await bot.get_context(interaction.message)
        await seek_play(ctx, -10)

    @discord.ui.button(label="⏸️", style=discord.ButtonStyle.secondary, custom_id="btn_pause")
    async def pause_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_id = interaction.guild.id
        vc = interaction.guild.voice_client
        if not vc:
            await interaction.response.defer()
            return

        if vc.is_playing():
            vc.pause()
            pause_times[guild_id] = time.time()
            button.label = "▶️"
            if guild_id in current_song and isinstance(self.view, PlayerLayoutView):
                elapsed = pause_times[guild_id] - start_times.get(guild_id, time.time()) - pause_durations.get(guild_id, 0)
                self.view.update_content(max(elapsed, 0), is_paused=True)
            await interaction.response.edit_message(view=self.view)
        elif vc.is_paused():
            vc.resume()
            if guild_id in pause_times:
                pause_durations[guild_id] = pause_durations.get(guild_id, 0) + (time.time() - pause_times[guild_id])
                del pause_times[guild_id]
            button.label = "⏸️"
            if guild_id in current_song and isinstance(self.view, PlayerLayoutView):
                elapsed = time.time() - start_times.get(guild_id, time.time()) - pause_durations.get(guild_id, 0)
                self.view.update_content(max(elapsed, 0), is_paused=False)
            await interaction.response.edit_message(view=self.view)
            restart_np_task(guild_id)
        else:
            await interaction.response.defer()

    @discord.ui.button(label="⏩", style=discord.ButtonStyle.secondary, custom_id="btn_ffw")
    async def ffw_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        ctx = await bot.get_context(interaction.message)
        await seek_play(ctx, 10)

    @discord.ui.button(label="⏭️", style=discord.ButtonStyle.primary, custom_id="btn_skip")
    async def skip_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_id = interaction.guild.id
        vc = interaction.guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            if guild_id in np_tasks:
                np_tasks[guild_id].cancel()
            await interaction.response.edit_message(
                view=make_notice_view("⏭️ スキップ", "曲をスキップしました。", discord.Color.blurple())
            )
            vc.stop()
        else:
            await interaction.response.defer()

    @discord.ui.button(label="⏹️", style=discord.ButtonStyle.danger, custom_id="btn_stop")
    async def stop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild_id = interaction.guild.id
        vc = interaction.guild.voice_client
        if vc:
            if guild_id in music_queues:
                music_queues[guild_id].clear()
            cancel_timeout(guild_id)
            if guild_id in np_tasks:
                np_tasks[guild_id].cancel()
            await vc.disconnect()
            if guild_id in current_song:
                del current_song[guild_id]
            np_views.pop(guild_id, None)
            await interaction.response.edit_message(
                view=make_notice_view("⏹️ 停止しました", "再生を停止し、キューをすべて消去して退出しました。", discord.Color.red())
            )
        else:
            await interaction.response.defer()

class PlayerLayoutView(discord.ui.LayoutView):
    def __init__(self, song, elapsed=0, is_paused=False, include_controls=True):
        super().__init__(timeout=None)
        self.song = song
        self.control_row = PlayerControlRow(is_paused=is_paused) if include_controls else None

        artist = song.get('artist')
        header_lines = [
            "### 🎶 Now Playing",
            f"**[{song['title']}]({song['url']})**",
        ]
        if artist:
            header_lines.append(f"-# {artist}")
        header_display = discord.ui.TextDisplay('\n'.join(header_lines))

        jacket_url = song.get('jacket_url')
        if is_valid_http_url(jacket_url):
            header_item = discord.ui.Section(
                header_display,
                accessory=discord.ui.Thumbnail(media=jacket_url),
            )
        else:
            header_item = header_display

        self.progress_display = discord.ui.TextDisplay(format_progress_text(song, elapsed))
        self.lyrics_display = discord.ui.TextDisplay(format_synced_lyrics(song, elapsed))

        children = [
            header_item,
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            self.progress_display,
            discord.ui.Separator(spacing=discord.SeparatorSpacing.small),
            self.lyrics_display,
        ]
        if self.control_row is not None:
            children.append(self.control_row)

        self.add_item(discord.ui.Container(*children, accent_color=discord.Color.green()))

    def update_content(self, elapsed, is_paused=None):
        self.progress_display.content = format_progress_text(self.song, elapsed)
        self.lyrics_display.content = format_synced_lyrics(self.song, elapsed)
        if is_paused is not None and self.control_row is not None:
            self.control_row.pause_btn.label = "▶️" if is_paused else "⏸️"

MIN_EDIT_INTERVAL = 1.1
MAX_EDIT_INTERVAL = 3.5
LYRIC_TRIGGER_MARGIN = 0.05

def calc_next_update_delay(song, elapsed, since_last_edit):
    """次の歌詞切り替わりに合わせて待機秒数を計算する（速すぎる歌詞は最小間隔で制限）"""
    min_wait = max(0.0, MIN_EDIT_INTERVAL - since_last_edit)

    if song.get('lyrics_status') == 'loading':
        return max(min_wait, 1.0)

    lrc_lines = song.get('lyrics') or []
    if not lrc_lines:
        return max(min_wait, MAX_EDIT_INTERVAL)

    timestamps = [ts for ts, _ in lrc_lines]
    next_idx = bisect.bisect_right(timestamps, elapsed)
    if next_idx >= len(timestamps):
        return max(min_wait, MAX_EDIT_INTERVAL)

    until_next = timestamps[next_idx] - elapsed
    if until_next + LYRIC_TRIGGER_MARGIN <= MAX_EDIT_INTERVAL:
        return max(min_wait, until_next + LYRIC_TRIGGER_MARGIN)

    # 間奏等で次の歌詞まで間がある場合は、次の歌詞更新と衝突しない位置でバーを途中更新する
    mid_wait = min(MAX_EDIT_INTERVAL, until_next - MIN_EDIT_INTERVAL)
    return max(min_wait, mid_wait)

def restart_np_task(guild_id):
    old_task = np_tasks.get(guild_id)
    if old_task and not old_task.done():
        old_task.cancel()
    np_tasks[guild_id] = asyncio.create_task(update_np_message(guild_id))

async def update_np_message(guild_id):
    last_edit_time = time.time()
    try:
        while True:
            guild = bot.get_guild(guild_id)
            if not guild:
                break
            vc = guild.voice_client

            if not vc or (not vc.is_playing() and not vc.is_paused() and not seeking.get(guild_id)):
                break
            if guild_id not in current_song or guild_id not in np_messages or guild_id not in np_views:
                break
            if vc.is_paused() or guild_id in pause_times:
                await asyncio.sleep(1.0)
                continue

            song = current_song[guild_id]
            now = time.time()
            elapsed = max(0.0, now - start_times.get(guild_id, now) - pause_durations.get(guild_id, 0))
            delay = calc_next_update_delay(song, elapsed, now - last_edit_time)
            await asyncio.sleep(delay)

            guild = bot.get_guild(guild_id)
            if not guild:
                break
            vc = guild.voice_client
            if not vc or (not vc.is_playing() and not vc.is_paused() and not seeking.get(guild_id)):
                break
            if guild_id not in current_song or guild_id not in np_messages or guild_id not in np_views:
                break
            if vc.is_paused() or guild_id in pause_times:
                continue

            msg = np_messages[guild_id]
            view = np_views[guild_id]
            now = time.time()
            elapsed = max(0.0, now - start_times.get(guild_id, now) - pause_durations.get(guild_id, 0))

            view.update_content(elapsed, is_paused=False)

            try:
                await msg.edit(view=view)
                last_edit_time = time.time()
            except discord.NotFound:
                break
            except Exception as e:
                print(f"Error updating NP message: {e}")
                break
    except asyncio.CancelledError:
        pass
    finally:
        if np_tasks.get(guild_id) is asyncio.current_task():
            del np_tasks[guild_id]

async def seek_play(ctx, seconds):
    guild_id = ctx.guild.id
    vc = ctx.voice_client
    if not vc or (not vc.is_playing() and not vc.is_paused()):
        return
    
    if guild_id not in current_song:
        return
        
    song = current_song[guild_id]
    duration = song.get('duration')
    
    if guild_id in pause_times:
        current_elapsed = pause_times[guild_id] - start_times.get(guild_id, time.time()) - pause_durations.get(guild_id, 0)
    else:
        current_elapsed = time.time() - start_times.get(guild_id, time.time()) - pause_durations.get(guild_id, 0)
        
    if current_elapsed < 0: current_elapsed = 0
    
    seek_time = current_elapsed + seconds
    
    if seek_time < 0: seek_time = 0
    if duration and seek_time >= duration:
        vc.stop()
        return

    seeking[guild_id] = True
    vc.stop()
    
    seek_opts = build_ffmpeg_options(song, seek_time=seek_time)
    
    try:
        source = discord.FFmpegPCMAudio(song['stream_url'], **seek_opts)
    except Exception as e:
        seeking[guild_id] = False
        return
        
    def after_playing(error):
        if seeking.get(guild_id):
            if guild_id in seeking:
                del seeking[guild_id]
            return
        if error:
            print(f'Player error: {error}')
        coro = play_next(ctx)
        asyncio.run_coroutine_threadsafe(coro, bot.loop)

    start_times[guild_id] = time.time() - seek_time
    pause_durations[guild_id] = 0
    if guild_id in pause_times:
        del pause_times[guild_id]
        
    vc.play(source, after=after_playing)
    
    if guild_id in np_messages and guild_id in np_views:
        try:
            view = np_views[guild_id]
            view.update_content(seek_time, is_paused=False)
            await np_messages[guild_id].edit(view=view)
        except Exception:
            pass
            
    restart_np_task(guild_id)


async def vc_timeout(ctx):
    try:
        await asyncio.sleep(300)
        vc = ctx.voice_client
        if vc and vc.is_connected() and not vc.is_playing():
            guild_id = ctx.guild.id
            if guild_id in np_tasks:
                np_tasks[guild_id].cancel()
            await vc.disconnect()
            if guild_id in music_queues:
                music_queues[guild_id].clear()
            if guild_id in current_song:
                del current_song[guild_id]
            if guild_id in timeout_tasks:
                del timeout_tasks[guild_id]
            await ctx.send(view=make_notice_view("💤 自動退出", "5分間何も再生されなかったため、自動的に退出しました。", discord.Color.dark_grey()))
    except asyncio.CancelledError:
        pass

def start_timeout(ctx):
    guild_id = ctx.guild.id
    cancel_timeout(guild_id)
    timeout_tasks[guild_id] = bot.loop.create_task(vc_timeout(ctx))

def cancel_timeout(guild_id):
    if guild_id in timeout_tasks:
        timeout_tasks[guild_id].cancel()
        del timeout_tasks[guild_id]


@bot.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return

    if before.channel is not None and before.channel != after.channel:
        vc = before.channel.guild.voice_client
        
        if vc and vc.channel == before.channel:
            humans = [m for m in vc.channel.members if not m.bot]
            
            if len(humans) == 0:
                guild_id = before.channel.guild.id
                
                if guild_id in np_tasks:
                    np_tasks[guild_id].cancel()
                
                await vc.disconnect()
                
                if guild_id in music_queues:
                    music_queues[guild_id].clear()
                if guild_id in current_song:
                    del current_song[guild_id]
                cancel_timeout(guild_id)
                
                if guild_id in active_text_channel:
                    await active_text_channel[guild_id].send(
                        view=make_notice_view("👋 自動退出", "ボイスチャンネルに誰もいなくなったため、自動的に退出しました。", discord.Color.dark_grey())
                    )


@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name}')
    await update_presence()

@bot.event
async def on_guild_join(guild):
    await update_presence()

@bot.event
async def on_guild_remove(guild):
    await update_presence()


def get_queue(guild_id):
    if guild_id not in music_queues:
        music_queues[guild_id] = []
    return music_queues[guild_id]

async def play_next(ctx):
    guild_id = ctx.guild.id
    queue = get_queue(guild_id)
    vc = ctx.voice_client

    if guild_id in np_tasks:
        np_tasks[guild_id].cancel()

    if not vc or not vc.is_connected():
        return

    if len(queue) > 0:
        song = queue.pop(0)
        current_song[guild_id] = song
        cancel_timeout(guild_id)

        # YouTube は extract_info 直後の数秒間 googlevideo URL に 403 を返すことがあるため待機する
        elapsed_since_extract = time.time() - song.get('extracted_at', 0)
        if elapsed_since_extract < 5.5:
            await asyncio.sleep(5.5 - elapsed_since_extract)
            vc = ctx.voice_client
            if not vc or not vc.is_connected():
                return

        start_times[guild_id] = time.time()
        pause_durations[guild_id] = 0
        if guild_id in pause_times:
            del pause_times[guild_id]

        try:
            source = discord.FFmpegPCMAudio(song['stream_url'], **build_ffmpeg_options(song))
        except Exception as e:
            print(f"Error creating audio source: {e}")
            await ctx.send(view=make_notice_view("❌ 読み込み失敗", f"曲の読み込みに失敗しました: {song['title']}", discord.Color.red()))
            coro = play_next(ctx)
            asyncio.run_coroutine_threadsafe(coro, bot.loop)
            return

        def after_playing(error):
            if seeking.get(guild_id):
                return
            if error:
                print(f'Player error: {error}')
            coro = play_next(ctx)
            asyncio.run_coroutine_threadsafe(coro, bot.loop)

        vc.play(source, after=after_playing)
        
        view = PlayerLayoutView(song, elapsed=0, is_paused=False, include_controls=True)
        msg = await ctx.send(view=view)
        np_messages[guild_id] = msg
        np_views[guild_id] = view
        
        restart_np_task(guild_id)
        
    else:
        if guild_id in current_song:
            del current_song[guild_id]
        if guild_id in np_tasks:
            np_tasks[guild_id].cancel()
        np_views.pop(guild_id, None)
            
        await ctx.send(view=make_notice_view("✅ 再生完了", "キュー内のすべての曲の再生が終了しました。", discord.Color.blue()))
        start_timeout(ctx)


@bot.command(name='play', aliases=['p'])
async def play(ctx, *, query: str):
    active_text_channel[ctx.guild.id] = ctx.channel
    
    if ctx.author.voice is None or ctx.author.voice.channel is None:
        await ctx.send(view=make_notice_view("❌ エラー", "ボイスチャンネルに参加してからコマンドを実行してください！", discord.Color.red()))
        return

    voice_channel = ctx.author.voice.channel
    vc = ctx.voice_client

    if vc is None:
        vc = await voice_channel.connect()
        await ctx.guild.change_voice_state(channel=voice_channel, self_deaf=True)
        start_timeout(ctx)
    elif vc.channel != voice_channel:
        await vc.move_to(voice_channel)
        await ctx.guild.change_voice_state(channel=voice_channel, self_deaf=True)

    msg = await ctx.send(view=make_notice_view("🔍 検索中", f"`{query}` を検索/取得中です...", discord.Color.yellow()))

    ytm_meta = None
    if not query.startswith(('http://', 'https://')):
        # MV による歌詞ズレを防ぐため、YouTube Music の公式音源を優先して探す
        ytm_meta = await search_youtube_music_song(query)
        search_query = ytm_meta['url'] if ytm_meta else f"ytsearch:{query}"
    else:
        search_query = query

    loop = asyncio.get_event_loop()
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(search_query, download=False))
            
            if 'entries' in info:
                if len(info['entries']) > 0:
                    info = info['entries'][0]
                else:
                    await msg.edit(view=make_notice_view("❌ 見つかりません", "検索結果が見つかりませんでした。", discord.Color.red()))
                    return

            artists_list = info.get('artists')
            fallback_artist = (
                ', '.join(artists_list) if isinstance(artists_list, list) and artists_list
                else (info.get('artist') or info.get('uploader') or '')
            ).replace(' - Topic', '').strip()

            track_name = (ytm_meta.get('track') if ytm_meta else None) or info.get('track') or info.get('title', 'Unknown Title')
            artist_name = (ytm_meta.get('artist') if ytm_meta else None) or fallback_artist
            jacket_url = (ytm_meta.get('jacket_url') if ytm_meta else None) or info.get('thumbnail')

            song_info = {
                'title': (ytm_meta.get('track') if ytm_meta and ytm_meta.get('track') else info.get('title', 'Unknown Title')),
                'track': track_name,
                'artist': artist_name,
                'jacket_url': jacket_url,
                'url': info.get('webpage_url', search_query),
                'stream_url': info['url'],
                'duration': info.get('duration'),
                'user_agent': info.get('http_headers', {}).get('User-Agent'),
                'extracted_at': time.time(),
                'lyrics': [],
                'lyrics_status': 'loading',
            }
            asyncio.create_task(load_lyrics_for_song(song_info))

            queue = get_queue(ctx.guild.id)
            queue.append(song_info)

            if not vc.is_playing() and not vc.is_paused():
                await msg.delete()
                await play_next(ctx)
            else:
                desc = f"**[{song_info['title']}]({song_info['url']})** をキューに追加しました。"
                if song_info['artist']:
                    desc += f"\n-# {song_info['artist']}"
                await msg.edit(view=make_notice_view("📝 キューに追加", desc, discord.Color.green(), thumbnail_url=song_info['jacket_url']))

        except Exception as e:
            await msg.edit(view=make_notice_view("❌ エラー", f"エラーが発生しました:\n`{str(e)}`", discord.Color.red()))


@bot.command(name='skip', aliases=['sk'])
async def skip(ctx):
    active_text_channel[ctx.guild.id] = ctx.channel
    vc = ctx.voice_client
    if vc and (vc.is_playing() or vc.is_paused()):
        await ctx.send(view=make_notice_view("⏭️ スキップ", "曲をスキップしました。", discord.Color.blurple()))
        vc.stop() 
    else:
        await ctx.send(view=make_notice_view("❌ エラー", "現在スキップする曲はありません。", discord.Color.red()))


@bot.command(name='forward', aliases=['fw'])
async def forward(ctx, seconds: int = 10):
    active_text_channel[ctx.guild.id] = ctx.channel
    await seek_play(ctx, seconds)


@bot.command(name='rewind', aliases=['rw'])
async def rewind(ctx, seconds: int = 10):
    active_text_channel[ctx.guild.id] = ctx.channel
    await seek_play(ctx, -seconds)


@bot.command(name='remove', aliases=['rm'])
async def remove(ctx, index: int):
    active_text_channel[ctx.guild.id] = ctx.channel
    guild_id = ctx.guild.id
    queue = get_queue(guild_id)

    if len(queue) == 0:
        await ctx.send(view=make_notice_view("📝 キュー空", "現在キューに曲はありません。", discord.Color.dark_grey()))
        return

    if 1 <= index <= len(queue):
        removed_song = queue.pop(index - 1)
        await ctx.send(view=make_notice_view("🗑️ 削除完了", f"キューから削除しました: **{removed_song['title']}**", discord.Color.green()))
    else:
        await ctx.send(view=make_notice_view("❌ エラー", f"無効な番号です。1から{len(queue)}の間で指定してください。", discord.Color.red()))

@remove.error
async def remove_error(ctx, error):
    if isinstance(error, commands.BadArgument):
        await ctx.send(view=make_notice_view("❌ エラー", "曲の番号を正しく入力してください。（例: `t!remove 1`）", discord.Color.red()))
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(view=make_notice_view("❌ エラー", "削除する曲の番号を指定してください。（例: `t!remove 1`）", discord.Color.red()))


@bot.command(name='queue', aliases=['q'])
async def queue(ctx):
    active_text_channel[ctx.guild.id] = ctx.channel
    guild_id = ctx.guild.id
    queue_list = get_queue(guild_id)
    
    description = ""
    
    vc = ctx.voice_client
    if guild_id in current_song and vc and (vc.is_playing() or vc.is_paused()):
        song = current_song[guild_id]
        description += f"**▶️ 0.** [{song['title']}]({song['url']}) *(現在再生中)*\n"
    
    if len(queue_list) == 0 and description == "":
        await ctx.send(view=make_notice_view("📝 キュー空", "現在キューに曲はありません。", discord.Color.dark_grey()))
    else:
        for i, song in enumerate(queue_list, 1):
            description += f"**{i}.** {song['title']}\n"
        
        await ctx.send(view=make_notice_view("📜 現在のキュー待ち", description.strip(), discord.Color.blue()))


@bot.command(name='nowplaying', aliases=['np'])
async def nowplaying(ctx):
    active_text_channel[ctx.guild.id] = ctx.channel
    vc = ctx.voice_client
    if vc and (vc.is_playing() or vc.is_paused()) and ctx.guild.id in current_song:
        song = current_song[ctx.guild.id]
        is_paused = vc.is_paused() or ctx.guild.id in pause_times
        if ctx.guild.id in pause_times:
            elapsed = pause_times[ctx.guild.id] - start_times.get(ctx.guild.id, time.time()) - pause_durations.get(ctx.guild.id, 0)
        else:
            elapsed = time.time() - start_times.get(ctx.guild.id, time.time()) - pause_durations.get(ctx.guild.id, 0)
        if elapsed < 0: elapsed = 0
        await ctx.send(view=PlayerLayoutView(song, elapsed=elapsed, is_paused=is_paused, include_controls=False))
    else:
        await ctx.send(view=make_notice_view("⏸️ 停止中", "現在再生中の曲はありません。", discord.Color.dark_grey()))


@bot.command(name='stop', aliases=['s'])
async def stop(ctx):
    active_text_channel[ctx.guild.id] = ctx.channel
    vc = ctx.voice_client
    guild_id = ctx.guild.id
    
    if guild_id in music_queues:
        music_queues[guild_id].clear()
        
    if guild_id in np_tasks:
        np_tasks[guild_id].cancel()
        
    if vc:
        cancel_timeout(guild_id)
        await vc.disconnect()
        if guild_id in current_song:
            del current_song[guild_id]
        np_views.pop(guild_id, None)
        await ctx.send(view=make_notice_view("⏹️ 停止しました", "再生を停止し、キューをすべて消去して退出しました。", discord.Color.red()))
    else:
        await ctx.send(view=make_notice_view("❌ エラー", "ボットはボイスチャンネルに接続していません。", discord.Color.red()))


@bot.command(name='help', aliases=['h'])
async def custom_help(ctx):
    active_text_channel[ctx.guild.id] = ctx.channel
    help_lines = [
        "プレフィックスは `t!` です。()内は省略形(エイリアス)です。\n",
        "**`t!play <URL/キーワード>` (`t!p`)**\n曲を検索・再生します。再生中の場合はキューに追加されます。",
        "**`t!skip` (`t!sk`)**\n現在の曲をスキップして、キューの次の曲を再生します。",
        "**`t!forward <秒数>` (`t!fw`)**\n曲を指定した秒数進めます。（デフォルト: 10秒）",
        "**`t!rewind <秒数>` (`t!rw`)**\n曲を指定した秒数巻き戻します。（デフォルト: 10秒）",
        "**`t!remove <番号>` (`t!rm`)**\nキューから指定した順番の曲を削除します。（例: `t!rm 1`）",
        "**`t!queue` (`t!q`)**\n順番待ち（キュー）に入っている曲のリストを表示します。",
        "**`t!nowplaying` (`t!np`)**\n現在再生中の曲の情報を表示します。",
        "**`t!stop` (`t!s`)**\n再生を停止し、キューをクリアしてVCから退出します。",
        "**`t!help` (`t!h`)**\nこのヘルプメッセージを表示します。",
    ]
    await ctx.send(view=make_notice_view("🎵 Toast Music コマンド一覧", "\n\n".join(help_lines), discord.Color.green(), footer="© 2026 li_mondo"))

if __name__ == '__main__':
    ensure_bgutil_server()
    bot.run(os.getenv('DISCORD_TOKEN'))
