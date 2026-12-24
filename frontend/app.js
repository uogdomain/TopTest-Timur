import { session } from './common.js';
import { auth } from './auth.js';

const path = location.pathname;
if (path === '/' || path === '/login' || path === '/registration') {
  if (session) location.replace('/blog');
  else auth(path === '/registration');
} else {
  const { blog } = await import("./blog.js");
  await blog(path);
}

// Do not restore passwords or a signed-out user's private screens from history.
window.addEventListener('pageshow', event => {
  if (event.persisted) location.reload();
});
