export type RoutePath = '/' | '/terms' | '/privacy';

export interface PageMeta {
  title: string;
  description: string;
}

export const ROUTES: RoutePath[] = ['/', '/terms', '/privacy'];

export const PAGE_META: Record<RoutePath, PageMeta> = {
  '/': {
    title: 'Toast Music — YouTube専用 Discord 音楽ボット',
    description:
      '他のボットが次々と切り捨てる YouTube / YouTube Music に特化した Discord 音楽ボット「Toast Music」。公式音源の優先検索、リアルタイム同期歌詞、シンプルな操作に対応。',
  },
  '/terms': {
    title: '利用規約 — Toast Music',
    description: 'Toast Music（YouTube特化型 Discord 音楽ボット）の利用規約です。',
  },
  '/privacy': {
    title: 'プライバシーポリシー — Toast Music',
    description:
      'Toast Music（YouTube特化型 Discord 音楽ボット）のプライバシーポリシーです。',
  },
};

export function normalizeRoute(pathname: string): RoutePath {
  const clean = pathname.replace(/\/+$/, '').replace(/\.html$/, '') || '/';
  if (clean === '/terms') return '/terms';
  if (clean === '/privacy') return '/privacy';
  return '/';
}
