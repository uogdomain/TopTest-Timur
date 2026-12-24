export const app = document.querySelector('#app');
export const session = JSON.parse(sessionStorage.getItem('toptest') || 'null');
export const fallback = 'Ошибка. Попробуйте еще раз позже';

export async function api(path, method = 'GET', body) {
  const headers = {};
  if (session) headers['X-Auth-Token'] = session.token;
  if (typeof body === 'string') headers['Content-Type'] = 'application/json';
  const response = await fetch('/api/' + path, { method, headers, body });
  if (response.status === 204) return;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const expired = response.status === 403 && data?.error === 'Необходимо авторизоваться';
    if (expired) sessionStorage.removeItem('toptest');
    const message = expired ? 'Необходимо авторизоваться' :
      typeof data?.message === 'string' && data.message || fallback;
    throw Object.assign(new Error(message), { status: response.status, data, expired });
  }
  if (!data) throw new Error(fallback);
  return data;
}

export function field(name, label, placeholder, type = 'text', autocomplete = 'off') {
  const control = type === 'textarea' ? '<textarea></textarea>' : '<input type="' + type + '">';
  const box = document.createElement('div');
  box.innerHTML = '<label></label><div class="control">' + control +
    '</div><p class="error" role="alert"></p>';
  const input = box.querySelector('input,textarea');
  input.id = input.name = box.querySelector('label').htmlFor = name;
  box.querySelector('label').textContent = label;
  input.placeholder = placeholder;
  input.autocomplete = autocomplete;
  input.required = true;
  const error = box.querySelector('.error');
  error.id = name + '-error';
  input.setAttribute('aria-describedby', error.id);
  function warn(message = '') {
    error.textContent = message;
    input.setAttribute('aria-invalid', String(Boolean(message)));
  }
  input.addEventListener('input', () => warn());
  return { box, input, warn };
}

export function onSubmit(form, action) {
  const button = form.querySelector('[type=submit]');
  const error = form.querySelector('.result');
  form.addEventListener('input', () => { error.textContent = ''; });
  form.onsubmit = async event => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    error.textContent = '';
    try {
      await action(message => { error.textContent = message; });
    } catch (e) {
      error.textContent = e.status ? e.message : fallback;
    } finally {
      button.disabled = false;
    }
  };
}

// Media is served by this application, including behind a forwarded HTTPS port.
export function media(image) {
  return image ? new URL(image.cdnUrl, location.origin).pathname : '';
}

export function photoPicker(avatar, previous = '') {
  const box = document.createElement('div');
  box.innerHTML = '<div class="photo"><button type="button" class="upload">' +
    '<span class="thumb" aria-hidden="true">+</span><span><span class="caption"></span><small></small></span></button>' +
    '<input type="file" accept=".jpg,.jpeg,.png" hidden>' +
    '<button type="button" class="remove link" hidden>Удалить</button></div><p class="error" role="alert"></p>';
  const input = box.querySelector('input');
  const upload = box.querySelector('.upload');
  const remove = box.querySelector('.remove');
  const thumb = box.querySelector('.thumb');
  const error = box.querySelector('.error');
  let file, removed = false, objectUrl;
  function refresh() {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = file && URL.createObjectURL(file);
    const src = objectUrl || (!removed && previous);
    thumb.textContent = '+';
    thumb.hidden = !src && !avatar;
    if (src) {
      const img = new Image();
      img.src = src;
      img.alt = '';
      thumb.replaceChildren(img);
    }
    remove.hidden = !src && !error.textContent;
    remove.textContent = error.textContent ? 'Сбросить' : 'Удалить';
    remove.ariaLabel = error.textContent ? 'Сбросить ошибку' : 'Удалить фото';
    box.querySelector('.caption').textContent = src ? 'Заменить фото' :
      avatar ? 'Загрузить фотографию' : 'Выберите фото или перетащите сюда';
    box.querySelector('small').textContent = 'Необязательно · PNG, JPG, JPEG до 2 МБ';
  }
  function choose(candidate) {
    if (!candidate) return;
    error.textContent = !/\.(jpe?g|png)$/i.test(candidate.name) ? 'Только jpg, jpeg, png' :
      candidate.size > 2 * 1024 * 1024 ? 'Максимальный размер 2Mb' : '';
    if (!error.textContent) file = candidate;
    refresh();
  }
  upload.onclick = () => input.click();
  input.onchange = () => { choose(input.files[0]); input.value = ''; };
  upload.ondragover = e => { e.preventDefault(); upload.classList.add('drag'); };
  upload.ondragleave = () => upload.classList.remove('drag');
  upload.ondrop = e => {
    e.preventDefault();
    upload.classList.remove('drag');
    choose(e.dataTransfer.files[0]);
  };
  remove.onclick = () => {
    if (!error.textContent) removed = true;
    file = null;
    error.textContent = '';
    refresh();
  };
  refresh();
  return {
    box,
    warn(message) { error.textContent = message; refresh(); },
    append(data) {
      if (error.textContent) return false;
      if (file) data.set('image', file);
      else if (removed && previous) data.set('removeImage', 'true');
      return true;
    },
  };
}
