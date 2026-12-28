import { ArrowLeft } from 'lucide-react';
import type { MouseEvent } from 'react';
import type { RoutePath } from '../router';

interface LegalPageProps {
  onNavigate: (event: MouseEvent<HTMLAnchorElement>, path: RoutePath) => void;
}

export function PrivacyPage({ onNavigate }: LegalPageProps) {
  return (
    <section className="section document-section">
      <div className="container container-narrow">
        <a href="/" className="back-link" onClick={(e) => onNavigate(e, '/')}>
          <ArrowLeft size={16} aria-hidden="true" />
          <span>ホームに戻る</span>
        </a>

        <header className="document-header">
          <h1>プライバシーポリシー</h1>
          <p className="document-meta">最終更新日: 2026年4月8日</p>
        </header>

        <article className="document-body">
          <p>
            Toast Music（以下、「本ボット」）は、利用者のプライバシーを尊重し、個人情報の取り扱いについて以下の通り定めます。
          </p>

          <h2>1. 収集する情報</h2>
          <p>
            本ボットは、サービスの提供および機能の維持のために、Discord APIを通じて以下の情報を取得・一時的に保存する場合があります。
          </p>
          <ul>
            <li>サーバーIDおよびチャンネルID（再生対象の特定のため）</li>
            <li>コマンドを実行したユーザーのID（権限確認およびクールダウン管理のため）</li>
            <li>再生リクエストされたYouTubeのURLや検索キーワード</li>
          </ul>

          <aside className="document-note">
            <p>
              本ボットは、メッセージの内容（コマンド実行に関連しないもの）を記録したり、ユーザーの個人を特定できる情報（メールアドレスなど）を収集することはありません。
            </p>
          </aside>

          <h2>2. 情報の利用目的</h2>
          <p>収集した情報は、以下の目的のみに使用されます。</p>
          <ul>
            <li>音楽再生機能の提供および制御</li>
            <li>エラーの検知、不具合の修正、および本ボットの品質向上</li>
            <li>悪質な利用（スパム行為など）の防止</li>
          </ul>

          <h2>3. 情報の保存期間</h2>
          <p>
            本ボットが一時的に保存する情報は、原則として再生セッション終了後に自動的に破棄されます。エラーログなどのシステムログは、品質向上の目的で一定期間保存される場合がありますが、定期的に削除されます。
          </p>

          <h2>4. 情報の第三者提供</h2>
          <p>
            本ボットは、法令に基づく場合やDiscordの利用規約に準拠する場合を除き、収集した情報を第三者に提供、販売、または共有することはありません。
          </p>

          <h2>5. データの削除</h2>
          <p>
            本ボットをサーバーからキック（追放）した場合、そのサーバーに関連する一時データは速やかに破棄されます。個別のデータ削除リクエストについても対応いたします。
          </p>

          <h2>6. Cookieおよびトラッキング</h2>
          <p>
            本ウェブサイトおよび本ボットは、Cookie、ウェブビーコン、その他のトラッキング技術を使用しません。
          </p>

          <h2>7. お問い合わせ</h2>
          <p>
            本ボットのプライバシーポリシーに関するお問い合わせやデータの削除リクエストは、開発者(li_mondo)までご連絡ください。
          </p>

          <h2>8. ポリシーの変更</h2>
          <p>
            本プライバシーポリシーは、必要に応じて変更されることがあります。変更があった場合は、本ページにて更新後の内容を掲載します。
          </p>

          <aside className="document-note">
            <p>
              ご不明な点がある場合は、公式開発者DM(li_mondo)よりお問い合わせください。
            </p>
          </aside>
        </article>

        <nav className="document-related" aria-label="関連ページ">
          <a href="/terms" onClick={(e) => onNavigate(e, '/terms')}>
            利用規約を読む
          </a>
        </nav>
      </div>
    </section>
  );
}
