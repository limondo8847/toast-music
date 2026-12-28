import { StrictMode } from 'react';
import { createRoot, hydrateRoot } from 'react-dom/client';
import App from './App';
import { normalizeRoute } from './router';
import './styles.css';

const container = document.getElementById('root');

if (container) {
  const initialPath = normalizeRoute(window.location.pathname);
  const app = (
    <StrictMode>
      <App initialPath={initialPath} />
    </StrictMode>
  );

  // SSGでプリレンダー済みのHTMLがある場合はハイドレーション、開発時は通常マウント
  if (container.hasChildNodes() && container.firstChild?.nodeType !== Node.COMMENT_NODE) {
    hydrateRoot(container, app);
  } else {
    createRoot(container).render(app);
  }
}
