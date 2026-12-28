import { StrictMode } from 'react';
import { renderToString } from 'react-dom/server';
import App from './App';
import { normalizeRoute, PAGE_META, ROUTES, type RoutePath } from './router';

export { PAGE_META, ROUTES };

export function render(url: string): { html: string; route: RoutePath } {
  const route = normalizeRoute(url);
  const html = renderToString(
    <StrictMode>
      <App initialPath={route} />
    </StrictMode>,
  );
  return { html, route };
}
