import { ArrowLeft } from 'lucide-react';
import type { MouseEvent } from 'react';
import type { RoutePath } from '../router';

interface LegalPageProps {
  onNavigate: (event: MouseEvent<HTMLAnchorElement>, path: RoutePath) => void;
}

export function TermsPage({ onNavigate }: LegalPageProps) {
  return (
    <section className="section document-section">
      <div className="container container-narrow">
        <a href="/" className="back-link" onClick={(e) => onNavigate(e, '/')}>
          <ArrowLeft size={16} aria-hidden="true" />
          <span>ホームに戻る</span>
        </a>

        <header className="document-header">
          <h1>利用規約</h1>
          <p className="document-meta">最終更新日: 2026年4月8日</p>
        </header>

        <article className="document-body">
          <p>
            この利用規約（以下、「本規約」といいます。）は、Toast Music（以下、「本ボット」といいます。）の提供条件及び、利用者の皆様との間の権利義務関係を定めるものです。
          </p>

          <h2>第1条（適用）</h2>
          <p>
            本規約は、本ボットの利用に関する一切の事項に適用されます。本ボットをDiscordサーバーに導入、または利用した時点で、本規約に同意したものとみなします。
          </p>

          <h2>第2条（禁止事項）</h2>
          <p>利用者は、本ボットの利用にあたり、以下の行為をしてはなりません。</p>
          <ul>
            <li>Discordの利用規約およびコミュニティガイドラインに違反する行為</li>
            <li>
              本ボットのサーバーやネットワークシステムに過度な負荷をかける行為（スパムコマンドの連投など）
            </li>
            <li>本ボットの不具合を意図的に悪用する行為</li>
            <li>本ボットのリバースエンジニアリング、逆コンパイル、逆アセンブルを行う行為</li>
            <li>その他、開発者が不適切と判断する行為</li>
          </ul>

          <h2>第3条（サービスの提供の停止等）</h2>
          <p>
            開発者は、以下のいずれかの事由があると判断した場合、利用者に事前に通知することなく本ボットの全部または一部の提供を停止または中断することができるものとします。
          </p>
          <ul>
            <li>システムの保守点検または更新を行う場合</li>
            <li>
              地震、落雷、火災、停電などの不可抗力によりサービスの提供が困難となった場合
            </li>
            <li>YouTubeのAPI仕様変更等により、サービス継続が困難となった場合</li>
            <li>その他、開発者がサービスの提供が困難と判断した場合</li>
          </ul>

          <h2>第4条（利用制限およびアクセス停止）</h2>
          <p>
            開発者は、利用者が以下のいずれかに該当する場合、事前の通知なく、利用者に対して本ボットの利用を制限し、またはアクセスを停止することができるものとします。
          </p>
          <ul>
            <li>本規約のいずれかの条項に違反した場合</li>
            <li>本ボットの運営を妨害した場合</li>
            <li>その他、開発者が利用を適当でないと判断した場合</li>
          </ul>

          <h2>第5条（免責事項）</h2>
          <p>
            本ボットは現状有姿（AS IS）で提供されます。開発者は、本ボットに事実上または法律上の瑕疵（安全性、信頼性、正確性、完全性、有効性、特定の目的への適合性、セキュリティなどに関する欠陥、エラーやバグ、権利侵害などを含みます）がないことを明示的にも黙示的にも保証しておりません。
          </p>
          <p>
            本ボットの利用によって生じたあらゆる損害について、開発者は一切の責任を負いません。
          </p>

          <h2>第6条（利用規約の変更）</h2>
          <p>
            開発者は、必要と判断した場合には、利用者に通知することなくいつでも本規約を変更することができるものとします。変更後の利用規約は、本ページに掲載した時点から効力を生じるものとします。
          </p>

          <aside className="document-note">
            <p>ご不明な点がある場合は、開発者DM(li_mondo)よりお問い合わせください。</p>
          </aside>
        </article>

        <nav className="document-related" aria-label="関連ページ">
          <a href="/privacy" onClick={(e) => onNavigate(e, '/privacy')}>
            プライバシーポリシーを読む
          </a>
        </nav>
      </div>
    </section>
  );
}
