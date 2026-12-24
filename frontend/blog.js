import { editor, actions } from './editor.js';
import { api, app, session, media, fallback } from './common.js';

function frame(feed = false) {
  app.innerHTML = '<header><nav><a href="/blog" class="logo">TOPTEST</a></nav></header><main class="page"></main>';
  const nav = app.querySelector('nav');
  if (feed) {
    nav.insertAdjacentHTML('beforeend', '<button class="link">Выйти</button>' +
      '<a class="button add" aria-label="Создать пост" href="/posts/new" title="Создать пост"><span aria-hidden="true">+</span></a>');
    nav.querySelector('button').onclick = () => {
      sessionStorage.removeItem('toptest');
      location.replace('/login');
    };
  } else nav.insertAdjacentHTML('beforeend', '<a href="/blog">Назад в блог</a>');
  return app.querySelector('main');
}

function problem(e) {
  const main = frame();
  document.title = 'Ошибка · TopTest';
  main.innerHTML = '<div class="empty"><h1></h1><a class="button"></a></div>';
  main.querySelector('h1').textContent = e.status ? e.message : fallback;
  const link = main.querySelector('a');
  link.href = e.expired ? '/login' : e.status === 404 || e.status === 403 ? '/blog' : location.pathname;
  link.textContent = e.expired ? 'Войти' : link.pathname === '/blog' && e.status ? 'В блог' : 'Повторить';
}

function cover(post, lazy) {
  const box = document.createElement('div');
  box.className = 'cover';
  box.textContent = 'Без фотографии';
  if (post.mainImage) {
    const img = new Image();
    img.alt = '';
    if (lazy) img.loading = 'lazy';
    img.onerror = () => { box.textContent = 'Без фотографии'; };
    img.src = media(post.mainImage);
    box.replaceChildren(img);
  }
  return box;
}

async function feed() {
  const main = frame(true);
  document.title = 'Блог · TopTest';
  main.innerHTML = '<h1>Блог</h1><section class="grid" aria-live="polite">Загрузка…</section>';
  const posts = await api('posts');
  const grid = main.querySelector('section');
  if (!posts.length) {
    grid.className = 'empty';
    grid.innerHTML = '<h2>Пока нет публикаций</h2><p class="muted">Опубликуйте первый пост в блоге.</p>' +
      '<a class="button" href="/posts/new"><span aria-hidden="true">+</span>Создать пост</a>';
    return;
  }
  grid.replaceChildren();
  for (const post of posts) {
    const card = document.createElement('a');
    card.className = 'card';
    card.href = '/posts/' + post.id;
    const title = document.createElement('h2');
    title.textContent = post.title;
    card.append(cover(post, true), title);
    grid.append(card);
  }
}

export function detail(post) {
  const main = frame();
  document.title = post.title + ' · TopTest';
  main.innerHTML = '<article><time></time><h1></h1><p class="content"></p></article>';
  const article = main.querySelector('article');
  const date = article.querySelector('time');
  date.dateTime = post.createdAt;
  date.textContent = new Date(post.createdAt).toLocaleDateString('ru-RU', {
    day: 'numeric', month: 'long', year: 'numeric',
  });
  const title = article.querySelector('h1');
  title.textContent = post.title;
  title.after(cover(post, false));
  article.querySelector('.content').textContent = post.content;
  if (post.authorId === session.id) actions(article, post, problem);
  window.scrollTo(0, 0);
}

export async function blog(path) {
  try {
    if (!session) throw Object.assign(new Error('Необходимо авторизоваться'), { status: 403, expired: true });
    if (path === '/blog') return await feed();
    if (path === '/posts/new') return editor(frame(), null, detail, problem);
    const id = path.split('/')[2];
    if (!/^[0-9]+$/.test(id)) throw Object.assign(new Error('Такого поста не существует'), { status: 404 });
    const main = frame();
    main.textContent = 'Загрузка…';
    const post = await api('posts/' + id);
    if (path.endsWith('/edit')) {
      if (post.authorId !== session.id)
        return problem({ status: 403, message: 'Только автор может изменять или удалять пост' });
      return editor(main, post, detail, problem);
    }
    detail(post);
  } catch (e) {
    problem(e);
  }
}
