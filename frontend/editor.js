import { api, field, media, onSubmit, photoPicker } from './common.js';

function counted(name, label, hint, max, initial = '') {
  const { box, input, warn } = field(name, label, hint, name === 'content' ? 'textarea' : 'text');
  const counter = document.createElement('small');
  box.querySelector('label').append(counter);
  input.value = initial;
  const length = text => Array.from(text).length;
  function refresh() {
    const clipped = length(input.value) > max;
    if (clipped) input.value = Array.from(input.value).slice(0, max).join('');
    counter.textContent = length(input.value) + ' / ' + max;
    if (clipped) warn(max + ' символов максимум');
  }
  input.addEventListener('beforeinput', event => {
    if (event.isComposing || !event.cancelable || !event.inputType.startsWith('insert')) return;
    const rest = input.value.slice(0, input.selectionStart) + input.value.slice(input.selectionEnd);
    if (length(rest) + length(event.data ?? '\n') > max) {
      event.preventDefault();
      warn(max + ' символов максимум');
    }
  });
  input.onpaste = event => {
    event.preventDefault();
    let value = event.clipboardData.getData('text/plain').replace(/\r\n?/g, '\n');
    if (name !== 'content') value = value.replace(/\n/g, '');
    const rest = input.value.slice(0, input.selectionStart) + input.value.slice(input.selectionEnd);
    const space = max - length(rest);
    input.setRangeText(Array.from(value).slice(0, space).join(''), input.selectionStart, input.selectionEnd, 'end');
    input.dispatchEvent(new Event('input', { bubbles: true }));
    if (length(value) > space) warn(max + ' символов максимум');
  };
  input.addEventListener('input', refresh);
  refresh();
  return box;
}

export function editor(main, post, saved, failed) {
  const title = post ? 'Редактировать пост' : 'Новый пост';
  document.title = title + ' · TopTest';
  main.innerHTML = '<section class="editor"><h1></h1><form novalidate><div class="submit">' +
    '<button type="submit" class="button"></button><p class="result error" role="alert"></p></div></form></section>';
  main.querySelector('h1').textContent = title;
  const form = main.querySelector('form');
  form.querySelector('button').textContent = post ? 'Сохранить изменения' : 'Опубликовать';
  const photo = photoPicker(false, media(post?.mainImage));
  form.prepend(
    counted('title', 'Название', 'Введите название', 40, post?.title),
    counted('description', 'Описание', 'Кратко опишите пост', 100, post?.description),
    counted('content', 'Текст поста', 'Поделитесь историей', 1000, post?.content),
    photo.box,
  );
  onSubmit(form, async report => {
    const body = new FormData(form);
    const missing = [...body.keys()].filter(name => !body.get(name).trim());
    if (missing.length) {
      if (!post) return report('Невозможно создать пустой пост');
      for (const name of missing) {
        form.elements[name].setAttribute('aria-invalid', 'true');
        document.getElementById(name + '-error').textContent = 'Это значение не должно быть пустым';
      }
      return report('Заполните обязательные поля');
    }
    if (!photo.append(body)) return;
    try {
      const result = post ? await api('posts/' + post.id, 'PUT', body) :
        (await api('createPost', 'POST', body)).item;
      history.replaceState(null, '', '/posts/' + result.id);
      saved(result);
    } catch (e) {
      if (e.status === 403 || e.status === 404) return failed(e);
      if (e.status === 400 && /jpg|размер|разрешение/.test(e.message)) return photo.warn(e.message);
      throw e;
    }
  });
}

export function actions(article, post, failed) {
  article.insertAdjacentHTML('beforeend', '<div class="actions"><a>Редактировать</a>' +
    '<button class="link">Удалить</button></div><dialog aria-labelledby="question">' +
    '<h2 id="question">Удалить пост?</h2><p></p><p class="error" role="alert"></p>' +
    '<div class="actions"><button class="link" autofocus>Отмена</button>' +
    '<button class="button">Удалить пост</button></div></dialog>');
  article.querySelector('a').href = '/posts/' + post.id + '/edit';
  const dialog = article.querySelector('dialog');
  dialog.querySelector('p').textContent = 'Публикацию «' + post.title + '» нельзя будет восстановить.';
  const [open, cancel, confirm] = article.querySelectorAll('button');
  open.onclick = () => dialog.showModal();
  cancel.onclick = () => dialog.close();
  dialog.oncancel = e => { if (confirm.disabled) e.preventDefault(); };
  confirm.onclick = async () => {
    cancel.disabled = confirm.disabled = true;
    try {
      await api('posts/' + post.id, 'DELETE');
      location.replace('/blog');
    } catch (e) {
      cancel.disabled = confirm.disabled = false;
      if (e.status === 403 || e.status === 404) return failed(e);
      dialog.querySelector('.error').textContent = e.status ? e.message : 'Не удалось удалить пост. Попробуйте ещё раз.';
    }
  };
}
