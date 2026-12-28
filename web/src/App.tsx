import { useEffect, useState, type MouseEvent } from 'react';
import {
  ArrowUpRight,
  Captions,
  Disc3,
  ListMusic,
  LogOut,
  SlidersHorizontal,
  Terminal,
} from 'lucide-react';
import { DiscordIcon, GitHubIcon, YouTubeIcon } from './components/BrandIcons';
import { CommandReference } from './components/CommandReference';
import { FaqSection } from './components/FaqSection';
import { SITE_CONFIG } from './config';
import { COMPARISON_ROWS } from './data/botData';
import { PrivacyPage } from './pages/PrivacyPage';
import { TermsPage } from './pages/TermsPage';
import { normalizeRoute, PAGE_META, type RoutePath } from './router';

interface AppProps {
  initialPath?: RoutePath;
}

export default function App({ initialPath = '/' }: AppProps) {
  const [route, setRoute] = useState<RoutePath>(initialPath);
  const hasInviteUrl = Boolean(SITE_CONFIG.discordInviteUrl);

  useEffect(() => {
    const onPopState = () => {
      setRoute(normalizeRoute(window.location.pathname));
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    const meta = PAGE_META[route];
    document.title = meta.title;
    const descEl = document.querySelector('meta[name="description"]');
    if (descEl) {
      descEl.setAttribute('content', meta.description);
    }
  }, [route]);

  const handleNavigate = (
    event: MouseEvent<HTMLAnchorElement>,
    targetPath: RoutePath,
    hash?: string,
  ) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }

    event.preventDefault();
    const nextUrl = hash ? `${targetPath}#${hash}` : targetPath;
    if (window.location.pathname !== targetPath || window.location.hash !== (hash ? `#${hash}` : '')) {
      window.history.pushState({}, '', nextUrl);
    }
    setRoute(targetPath);

    if (hash) {
      window.requestAnimationFrame(() => {
        document.getElementById(hash)?.scrollIntoView({ behavior: 'smooth' });
      });
    } else {
      window.scrollTo({ top: 0, behavior: 'auto' });
    }
  };

  return (
    <div className="site-shell">
      <header className="site-header">
        <div className="container header-inner">
          <a
            href="/"
            className="brand-link"
            onClick={(e) => handleNavigate(e, '/')}
          >
            <span className="brand-mark" aria-hidden="true">
              <img src="/favicon.png" width={28} height={28}></img>
            </span>
            <span className="brand-name">{SITE_CONFIG.botName}</span>
          </a>

          <nav className="header-nav" aria-label="メインナビゲーション">
            <a
              href="/#why-youtube"
              onClick={(e) => handleNavigate(e, '/', 'why-youtube')}
            >
              YouTube特化
            </a>
            <a
              href="/#features"
              onClick={(e) => handleNavigate(e, '/', 'features')}
            >
              機能
            </a>
            <a
              href="/#commands"
              onClick={(e) => handleNavigate(e, '/', 'commands')}
            >
              コマンド
            </a>
            <a
              href="/#setup"
              onClick={(e) => handleNavigate(e, '/', 'setup')}
            >
              使い方
            </a>
            <a
              href="/#faq"
              onClick={(e) => handleNavigate(e, '/', 'faq')}
            >
              FAQ
            </a>
          </nav>

          {hasInviteUrl ? (
            <a
              href={SITE_CONFIG.discordInviteUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary btn-sm"
            >
              <DiscordIcon width={16} height={16} />
              <span>Discordに追加</span>
            </a>
          ) : (
            <a
              href="/#setup"
              className="btn btn-primary btn-sm"
              onClick={(e) => handleNavigate(e, '/', 'setup')}
            >
              <Terminal size={15} />
              <span>使い始める</span>
            </a>
          )}
        </div>
      </header>

      <main id="top">
        {route === '/terms' ? (
          <TermsPage onNavigate={handleNavigate} />
        ) : route === '/privacy' ? (
          <PrivacyPage onNavigate={handleNavigate} />
        ) : (
          <>
            <section className="hero-section">
              <div className="container hero-grid">
                <div className="hero-copy">
                  <p className="hero-kicker">
                    <YouTubeIcon width={16} height={16} className="kicker-icon" />
                    <span>YouTube / YouTube Music 専用 Discord ボット</span>
                  </p>

                  <h1>
                    他のボットが切り捨てた
                    <br />
                    YouTubeを、そのまま再生。
                  </h1>

                  <p className="hero-lead">
                    多くの音楽ボットが YouTube 対応を終了するなか、{SITE_CONFIG.botName} は
                    YouTube と YouTube Music の再生だけに絞り込んで開発しています。
                    公式音源の優先検索と同期歌詞表示を、シンプルなコマンドとボタン操作だけで使えます。
                  </p>

                  <div className="hero-actions">
                    {hasInviteUrl ? (
                      <a
                        href={SITE_CONFIG.discordInviteUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn btn-primary"
                      >
                        <DiscordIcon width={18} height={18} />
                        <span>サーバーに追加する</span>
                        <ArrowUpRight size={16} />
                      </a>
                    ) : (
                      <a
                        href="/#setup"
                        className="btn btn-primary"
                        onClick={(e) => handleNavigate(e, '/', 'setup')}
                      >
                        <DiscordIcon width={18} height={18} />
                        <span>使い方を見る</span>
                      </a>
                    )}

                    <a
                      href="/#commands"
                      className="btn btn-secondary"
                      onClick={(e) => handleNavigate(e, '/', 'commands')}
                    >
                      <Terminal size={16} />
                      <span>コマンド一覧</span>
                    </a>
                  </div>

                  <dl className="hero-facts">
                    <div>
                      <dt>対応ソース</dt>
                      <dd>YouTube / YouTube Music のみ</dd>
                    </div>
                    <div>
                      <dt>プレフィックス</dt>
                      <dd>
                        <code>{SITE_CONFIG.prefix}</code>
                      </dd>
                    </div>
                    <div>
                      <dt>歌詞連携</dt>
                      <dd>LRCLIB リアルタイム同期</dd>
                    </div>
                  </dl>
                </div>

                <div className="hero-preview">
                  <figure className="discord-preview">
                    <div className="discord-preview-bar">
                      <span className="discord-channel"># music</span>
                      <figcaption className="discord-preview-caption">
                        実際のプレイヤー表示
                      </figcaption>
                    </div>
                    <div className="discord-screenshot-frame">
                      <img
                        src="/screenshot.png"
                        alt="Toast Music の Discord プレイヤー表示画面（再生中の曲・進行状況バー・同期歌詞・操作ボタン）"
                        width={416}
                        height={410}
                        className="discord-screenshot"
                      />
                    </div>
                  </figure>
                </div>
              </div>
            </section>

            <section id="why-youtube" className="section section-muted">
              <div className="container">
                <div className="section-split">
                  <div className="section-intro">
                    <h2>
                      他ソースを増やさず、
                      <br />
                      YouTube 一本に絞る理由。
                    </h2>
                    <p>
                      有名ボットの多くは仕様変更や制限強化を理由に YouTube を切り捨て、別サービスの楽曲へ置き換えたり有料プランへ移行したりしています。
                    </p>
                    <p>
                      {SITE_CONFIG.botName} は機能を広げすぎず、YouTube の URL 再生と YouTube Music
                      の楽曲検索が安定して動き続けることだけを最優先に設計しています。
                    </p>
                  </div>

                  <div className="comparison-wrap">
                    <table className="comparison-table">
                      <thead>
                        <tr>
                          <th scope="col">項目</th>
                          <th scope="col">一般的な音楽ボット</th>
                          <th scope="col" className="col-highlight">
                            {SITE_CONFIG.botName}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {COMPARISON_ROWS.map((row) => (
                          <tr key={row.label}>
                            <th scope="row">{row.label}</th>
                            <td>{row.generalBots}</td>
                            <td className="col-highlight">{row.toastMusic}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </section>

            <section id="features" className="section">
              <div className="container">
                <div className="section-header">
                  <h2>普段使いに必要な機能だけを、過不足なく。</h2>
                  <p>
                    Discord のボイスチャンネルで音楽を聴くために必要な操作を、余計な手順なしで揃えています。
                  </p>
                </div>

                <div className="feature-list">
                  <article className="feature-item">
                    <div className="feature-icon" aria-hidden="true">
                      <Disc3 size={20} />
                    </div>
                    <div>
                      <h3>YouTube Music の公式音源を優先検索</h3>
                      <p>
                        曲名で検索したときは YouTube Music の楽曲カテゴリを先に参照します。MV の長いイントロや効果音によるテンポ・歌詞のズレを抑え、ジャケット画像もきれいに取得します。
                      </p>
                    </div>
                  </article>

                  <article className="feature-item">
                    <div className="feature-icon" aria-hidden="true">
                      <Captions size={20} />
                    </div>
                    <div>
                      <h3>再生位置に追従する同期歌詞表示</h3>
                      <p>
                        LRCLIB からタイムスタンプ付き歌詞を取得し、現在のフレーズと前後 1 行をプレイヤーメッセージ内で自動更新します。シークや一時停止にも追従します。
                      </p>
                    </div>
                  </article>

                  <article className="feature-item">
                    <div className="feature-icon" aria-hidden="true">
                      <SlidersHorizontal size={20} />
                    </div>
                    <div>
                      <h3>メッセージ内ボタンと秒単位シーク</h3>
                      <p>
                        10 秒戻し、一時停止・再開、10 秒送り、スキップ、停止をメッセージ下部のボタンから直接操作できます。任意の秒数指定による早送り・巻き戻しにも対応しています。
                      </p>
                    </div>
                  </article>

                  <article className="feature-item">
                    <div className="feature-icon" aria-hidden="true">
                      <ListMusic size={20} />
                    </div>
                    <div>
                      <h3>シンプルなキュー管理</h3>
                      <p>
                        再生中に <code>t!play</code> を追加送信すると自動で順番待ちに入ります。<code>t!queue</code> で一覧を確認し、不要な曲だけ番号指定で削除できます。
                      </p>
                    </div>
                  </article>

                  <article className="feature-item">
                    <div className="feature-icon" aria-hidden="true">
                      <LogOut size={20} />
                    </div>
                    <div>
                      <h3>無人と放置を検知して自動退出</h3>
                      <p>
                        ボイスチャンネルに誰もいなくなると即座にキューをクリアして退出します。再生終了後に 5 分間操作がない場合も自動で退出するため、呼びっぱなしになりません。
                      </p>
                    </div>
                  </article>
                </div>
              </div>
            </section>

            <section id="commands" className="section section-muted">
              <div className="container">
                <div className="section-header">
                  <h2>コマンド一覧</h2>
                  <p>
                    すべてのコマンドはプレフィックス <code>{SITE_CONFIG.prefix}</code> で実行でき、短い省略形（エイリアス）にも対応しています。
                  </p>
                </div>

                <CommandReference />
              </div>
            </section>

            <section id="setup" className="section">
              <div className="container">
                <div className="section-header">
                  <h2>使い始めるまでの 3 ステップ</h2>
                  <p>初期設定や専用チャンネルの作成は不要です。</p>
                </div>

                <ol className="steps-list">
                  <li>
                    <span className="step-num">01</span>
                    <div className="step-content">
                      <h3>サーバーにボットを導入する</h3>
                      <p>
                        {SITE_CONFIG.botName} をサーバーに招待します。ボイスチャンネルへの接続・発言と、テキストチャンネルへのメッセージ送信権限があれば動作します。
                      </p>
                    </div>
                  </li>
                  <li>
                    <span className="step-num">02</span>
                    <div className="step-content">
                      <h3>ボイスチャンネルに参加する</h3>
                      <p>
                        普段使っているボイスチャンネルに入室します。ボットは自動でスピーカーミュート状態で参加します。
                      </p>
                    </div>
                  </li>
                  <li>
                    <span className="step-num">03</span>
                    <div className="step-content">
                      <h3>
                        <code>t!play</code> で曲名か YouTube URL を送る
                      </h3>
                      <p>
                        たとえば <code>t!p 曲名</code> や <code>t!p https://youtu.be/...</code> と入力するだけで再生が始まります。
                      </p>
                    </div>
                  </li>
                </ol>
              </div>
            </section>

            <section id="faq" className="section section-muted">
              <div className="container container-narrow">
                <div className="section-header">
                  <h2>よくある質問</h2>
                </div>
                <FaqSection />
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div className="footer-left">
            <span className="footer-brand">{SITE_CONFIG.botName}</span>
            <span className="footer-copy">
              © {SITE_CONFIG.copyrightYear} {SITE_CONFIG.author}
            </span>
          </div>

          <div className="footer-links">
            <a
              href="/#commands"
              onClick={(e) => handleNavigate(e, '/', 'commands')}
            >
              コマンド
            </a>
            <a
              href="/terms"
              aria-current={route === '/terms' ? 'page' : undefined}
              onClick={(e) => handleNavigate(e, '/terms')}
            >
              利用規約
            </a>
            <a
              href="/privacy"
              aria-current={route === '/privacy' ? 'page' : undefined}
              onClick={(e) => handleNavigate(e, '/privacy')}
            >
              プライバシーポリシー
            </a>
            <a
              href={SITE_CONFIG.githubUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="footer-github"
            >
              <GitHubIcon width={15} height={15} />
              <span>GitHub</span>
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
