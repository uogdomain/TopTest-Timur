import { app, api, field, fallback, photoPicker, onSubmit } from './common.js';

function validate(data, register) {
  const errors = {};
  const empty = register ? 'Это значение не должно быть пустым' : 'Поле не может быть пустым';
  for (const [key, value] of Object.entries(data)) {
    if (!value.trim()) errors[key] = empty;
    else if (['firstName', 'lastName', 'username'].includes(key)) {
      const length = Array.from(value).length;
      if (length < 3 || length > 20) errors[key] = register ?
        'Значение не должно быть менее 3 и более 20 символов' :
        'Неправильный логин. Может быть не менее 3 и не более 20 символов';
      else if (key === 'username' && !/^[a-zA-Z0-9]+$/.test(value))
        errors[key] = 'Неправильный логин. Может состоять только из латинских букв и цифр, без спецсимволов';
    }
  }
  if (!register) return errors;
  if (!/^\+\d{11}$/.test(data.phone)) errors.phone ||= 'Укажите верный номер телефона';
  const date = new Date();
  const born = new Date(data.birthDay);
  const ahead = born.getUTCMonth() > date.getMonth() ||
    (born.getUTCMonth() === date.getMonth() && born.getUTCDate() > date.getDate());
  const age = date.getFullYear() - born.getUTCFullYear() - Number(ahead);
  if (!(age >= 18 && age <= 100)) errors.birthDay ||= 'Укажите верную дату рождения';
  const length = Array.from(data.password).length;
  if (length < 8 || length > 12 || ![/[a-z]/, /[A-Z]/, /\d/, /[!-\/:-@\[-\x60{-~]/].every(re => re.test(data.password)))
    errors.password ||= 'Пароль от 8 до 12 символов, обязательно буква латиницы, цифра, спецсимвол, буквы в разном регистре';
  return errors;
}

function success(panel, account, password) {
  document.title = 'Аккаунт создан · TopTest';
  panel.innerHTML = '<h1>Аккаунт создан</h1><p class="muted"></p>' +
    '<button class="key" aria-expanded="false"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">' +
    '<circle cx="7" cy="16" r="5"/><path d="M10.5 12.5 21 2m-5 5 3 3m-1-6 4 4"/></svg><span></span></button>' +
    '<div class="credentials" hidden></div><a class="button" href="/login">Перейти ко входу</a>';
  panel.querySelector('p').textContent = 'Пользователь № ' + account.id;
  const key = panel.querySelector('button');
  const label = key.querySelector('span');
  const details = panel.querySelector('.credentials');
  label.textContent = 'Показать данные для входа';
  key.onclick = () => {
    details.hidden = !details.hidden;
    key.setAttribute('aria-expanded', String(!details.hidden));
    label.textContent = details.hidden ? 'Показать данные для входа' : 'Скрыть данные для входа';
    details.textContent = details.hidden ? '' : 'Логин  ' + account.username + '\nПароль  ' + password;
  };
  window.addEventListener('pagehide', () => {
    password = '';
    details.replaceChildren();
    key.onclick = null;
  }, { once: true });
  window.scrollTo(0, 0);
  key.focus({ preventScroll: true });
}

export function auth(register) {
  const title = register ? 'Создать аккаунт' : 'Войдите в аккаунт';
  document.title = title + ' · TopTest';
  app.innerHTML = '<main class="auth"><div class="brand"><div class="logo">TOPTEST</div>' +
    '<div class="pitch">Делись<br>эмоциями<p>Платформа для твоих историй</p></div></div>' +
    '<section class="panel"><div><h1></h1><form novalidate><div class="submit">' +
    '<button class="button" type="submit"></button><p class="result error" role="alert"></p></div></form>' +
    '<p class="switch"></p></div></section></main>';
  const panel = app.querySelector('section > div');
  const form = panel.querySelector('form');
  panel.querySelector('h1').textContent = title;
  form.querySelector('button').textContent = register ? 'Зарегистрироваться' : 'Войти';
  panel.querySelector('.switch').innerHTML = register ?
    'Уже есть аккаунт? <a href="/login">Войти</a>' : 'Нет аккаунта? <a href="/registration">Регистрация</a>';
  const fields = {};
  const avatar = register && photoPicker(true);
  if (register) {
    panel.classList.add('signup');
    form.insertAdjacentHTML('beforebegin', '<p class="muted">Все поля обязательны, кроме фото</p>');
    form.prepend(avatar.box);
    fields.firstName = field('firstName', 'Имя', 'Введите имя', 'text', 'given-name');
    fields.lastName = field('lastName', 'Фамилия', 'Введите фамилию', 'text', 'family-name');
  }
  fields.username = field('username', 'Логин', 'Введите логин', 'text', 'username');
  fields.username.input.autocapitalize = 'none';
  if (register) {
    fields.phone = field('phone', 'Телефон', '+7XXXXXXXXXX', 'tel', 'tel');
    fields.birthDay = field('birthDay', 'Дата рождения', '', 'date', 'bday');
    const date = fields.birthDay.input;
    date.addEventListener('click', () => {
      // Keep native keyboard and touch input if the browser owns the picker.
      if (typeof date.showPicker !== 'function') return;
      try {
        date.showPicker();
      } catch (error) {
        if (!(error instanceof DOMException)) throw error;
      }
    });
  }
  fields.password = field('password', 'Пароль', register ? 'Придумайте пароль' : 'Введите пароль',
    'password', register ? 'new-password' : 'current-password');
  const password = fields.password.input;
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'eye';
  toggle.ariaLabel = 'Показать пароль';
  toggle.setAttribute('aria-controls', password.id);
  toggle.setAttribute('aria-pressed', 'false');
  toggle.onclick = () => {
    const show = password.type === 'password';
    password.type = show ? 'text' : 'password';
    toggle.ariaLabel = show ? 'Скрыть пароль' : 'Показать пароль';
    toggle.setAttribute('aria-pressed', String(show));
    toggle.classList.toggle('visible', show);
  };
  password.after(toggle);
  if (register) {
    const hint = document.createElement('small');
    hint.id = 'password-hint';
    hint.textContent = '8–12 символов, заглавная и строчная латинские буквы, цифра и спецсимвол.';
    fields.password.box.append(hint);
    password.setAttribute('aria-describedby', 'password-hint password-error');
  }
  form.querySelector('.submit').before(...Object.values(fields).map(f => f.box));
  window.addEventListener('pagehide', () => { password.value = ''; }, { once: true });
  onSubmit(form, async report => {
    const body = new FormData(form);
    if (register) for (const name of ['firstName', 'lastName']) body.set(name, body.get(name).trim());
    const data = Object.fromEntries(body);
    const errors = validate(data, register);
    for (const [key, f] of Object.entries(fields)) f.warn(errors[key]);
    const invalid = Object.keys(errors)[0];
    if (invalid) return fields[invalid].input.focus();
    if (register && !avatar.append(body)) return;
    try {
      if (register) {
        const { item } = await api('registration', 'POST', body);
        password.value = '';
        success(panel, item, data.password);
      } else {
        const { token, id, username } = await api('login', 'POST', JSON.stringify(data));
        sessionStorage.setItem('toptest', JSON.stringify({ token, id, username }));
        password.value = '';
        location.replace('/blog');
      }
    } catch (e) {
      if (register && Array.isArray(e.data?.message)) {
        for (const { path, message } of e.data.message) {
          if (path === 'image') avatar.warn(message);
          else if (Object.hasOwn(fields, path)) fields[path].warn(message);
          else report(message);
        }
        panel.querySelector('.error:not(:empty)')?.scrollIntoView({ block: 'center' });
      } else report(e.status === 401 ? 'Проверьте логин и пароль' : fallback);
    }
  });
}
