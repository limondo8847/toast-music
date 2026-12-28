export type CommandCategory = 'playback' | 'queue' | 'info';

export interface BotCommand {
  name: string;
  alias: string;
  args?: string;
  usage: string;
  description: string;
  category: CommandCategory;
}

export const BOT_COMMANDS: BotCommand[] = [
  {
    name: 't!play',
    alias: 't!p',
    args: '<URL / キーワード>',
    usage: 't!play <URL / キーワード>',
    description:
      'YouTube の URL または曲名で検索して再生します。キーワード検索時は YouTube Music の公式音源を優先します。再生中はキューへ追加されます。',
    category: 'playback',
  },
  {
    name: 't!skip',
    alias: 't!sk',
    usage: 't!skip',
    description: '現在再生中の曲をスキップして、キューの次の曲へ進みます。',
    category: 'playback',
  },
  {
    name: 't!forward',
    alias: 't!fw',
    args: '[秒数]',
    usage: 't!forward 10',
    description: '再生位置を指定した秒数だけ進めます。秒数を省略すると 10 秒進みます。',
    category: 'playback',
  },
  {
    name: 't!rewind',
    alias: 't!rw',
    args: '[秒数]',
    usage: 't!rewind 10',
    description: '再生位置を指定した秒数だけ巻き戻します。秒数を省略すると 10 秒戻ります。',
    category: 'playback',
  },
  {
    name: 't!stop',
    alias: 't!s',
    usage: 't!stop',
    description: '再生を停止し、キューをすべて消去してボイスチャンネルから退出します。',
    category: 'playback',
  },
  {
    name: 't!queue',
    alias: 't!q',
    usage: 't!queue',
    description: '現在再生中の曲と、順番待ちに入っているキューの一覧を表示します。',
    category: 'queue',
  },
  {
    name: 't!remove',
    alias: 't!rm',
    args: '<番号>',
    usage: 't!remove 1',
    description: 'キュー内から指定した番号の曲を削除します。',
    category: 'queue',
  },
  {
    name: 't!nowplaying',
    alias: 't!np',
    usage: 't!nowplaying',
    description: '再生中の曲タイトル、進行状況バー、現在の同期歌詞を表示します。',
    category: 'info',
  },
  {
    name: 't!help',
    alias: 't!h',
    usage: 't!help',
    description: '利用可能なコマンド一覧とエイリアスをチャンネルに表示します。',
    category: 'info',
  },
];

export interface ComparisonRow {
  label: string;
  generalBots: string;
  toastMusic: string;
}

export const COMPARISON_ROWS: ComparisonRow[] = [
  {
    label: 'YouTube 再生',
    generalBots: '相次いで対応終了・再生不可、または別ソースへ強制置換',
    toastMusic: 'YouTube / YouTube Music に完全特化して直接再生',
  },
  {
    label: '曲名検索の精度',
    generalBots: 'MV や無関係なアップロード動画が混ざりやすい',
    toastMusic: 'YouTube Music の楽曲カテゴリから公式音源を優先取得',
  },
  {
    label: '同期歌詞',
    generalBots: '非対応、または別コマンドでの静的テキスト表示のみ',
    toastMusic: 'LRCLIB と連携し、再生位置に合わせて自動で歌詞を更新',
  },
  {
    label: '操作体系',
    generalBots: '多機能化による複雑な設定や課金ロックが多い',
    toastMusic: 'プレフィックス t! とプレイヤー内のボタンだけで完結',
  },
];

export interface FaqItem {
  question: string;
  answer: string;
}

export const FAQ_ITEMS: FaqItem[] = [
  {
    question: 'Spotify や SoundCloud には対応していますか？',
    answer:
      '対応していません。他ボットが次々と切り捨てる YouTube / YouTube Music の再生を安定して維持することに集中するため、意図的に YouTube 専用としています。',
  },
  {
    question: 'YouTube の URL を貼らなくても曲名だけで再生できますか？',
    answer:
      'はい。「t!play 曲名」と入力すると、まず YouTube Music の楽曲（Songs）から公式音源を優先的に探して再生します。該当しない場合は通常の YouTube 検索へフォールバックします。',
  },
  {
    question: '同期歌詞が表示されない曲があるのはなぜですか？',
    answer:
      '同期歌詞は LRCLIB のデータベースを参照しています。インストゥルメンタル楽曲やデータベースに未登録の曲では歌詞は表示されません。',
  },
  {
    question: '使い終わったあとにボットがボイスチャンネルに残り続けませんか？',
    answer:
      'ボイスチャンネルに誰もいなくなると自動でキューをクリアして退出します。また、再生完了後に 5 分間操作がない場合も自動で退出するため放置の心配はありません。',
  },
  {
    question: 'コマンドは毎回フルスペルで打つ必要がありますか？',
    answer:
      'すべてのコマンドに短いエイリアスを用意しています。たとえば再生は「t!p」、スキップは「t!sk」、キュー確認は「t!q」で実行でき、再生中はメッセージ内のボタンからも操作できます。',
  },
];
