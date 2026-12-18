'use strict';
const $ = (s) => document.querySelector(s);
const all = (s) => Array.from(document.querySelectorAll(s));
const make = (tag, cls = '', text = '') => {
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = text;
  return el;
};
const icon = (name) => {
  const el = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(el.namespaceURI, 'use');
  use.setAttribute('href', '#' + name);
  el.append(use);
  return el;
};
const token = location.hash.slice(1) || sessionStorage.getItem('panel');
if (location.hash) {
  sessionStorage.setItem('panel', token);
  history.replaceState(null, '', '/');
}
let english = sessionStorage.getItem('lang') === 'en';
let state,
  busy = false,
  dirty = false,
  ended = false,
  page = 'home',
  toastTimer;
const txt = (zh, en) => (english ? en : zh);
const lookup = (arr) => txt(...arr);
const translate = () => {
  document.documentElement.lang = txt('zh-Hant', 'en');
  document.title = 'Sakura AI · ' + txt('控制面板', 'Control panel');
  $('#language').textContent = txt('EN', '繁中');
  all('[data-en]').forEach((el) => {
    if (!el.dataset.zh) el.dataset.zh = el.textContent;
    el.textContent = txt(el.dataset.zh, el.dataset.en);
  });
};
function toast(message) {
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($('#toast').hidden = true), 4200);
}
function alertBox(message = '') {
  $('#alert').textContent = message;
  $('#alert').hidden = !message;
}
const errors = {
  locked: ['這項設定由系統環境變數管理。', 'This field is set by the process environment.'],
  running: ['請先停止機器人。', 'Stop Sakura first.'],
  storage: ['無法寫入本機設定檔。', 'Cannot write the local configuration file.'],
  invalid: ['請檢查金鑰、權杖和本機網址。', 'Check your keys, tokens and local URL.'],
  format: ['請使用單行文字，最多 2048 字。', 'Use a single line with at most 2048 characters.'],
  symlink: ['請使用一般的 .env 檔案。', 'Use a regular .env file.'],
};
async function api(action, body) {
  const options = { headers: { Authorization: 'Bearer ' + token } };
  if (body !== undefined) {
    options.method = 'POST';
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body);
  }
  const r = await fetch('/api/' + action, options);
  if (r.status === 403)
    throw Error(
      txt('連結已失效。請從 Sakura 重新開啟面板。', 'Reopen the panel from Sakura to sign in.'),
    );
  if (!r.ok) {
    const issue = (await r.json().catch(() => ({}))).error || 'invalid';
    const field = document.getElementById(issue);
    if (field) field.focus();
    throw Error(
      errors[issue] ? lookup(errors[issue]) : txt('請檢查欄位：', 'Check this field: ') + issue,
    );
  }
  return r.json();
}
function go(next, focus) {
  if (
    dirty &&
    next !== 'config' &&
    !confirm(txt('離開並捨棄未儲存的變更？', 'Discard unsaved changes?'))
  )
    return;
  page = next;
  all('main>section').forEach((el) => (el.hidden = el.id !== page));
  all('[data-tab]').forEach((b) => {
    if (b.dataset.tab === page) b.setAttribute('aria-current', 'page');
    else b.removeAttribute('aria-current');
  });
  if (state) buildForm();
  window.scrollTo({ top: 0 });
  if (focus) document.getElementById('group-' + focus).scrollIntoView({ block: 'start' });
}
function makeCard(id, title) {
  const btn = make('button', 'card');
  const mark = make('div', 'icon ' + id);
  mark.append(icon(id));
  btn.id = 'card-' + id;
  btn.append(mark, make('div', 'state'), make('b', '', title), make('small'), icon('chev'));
  btn.onclick = () => go('config', id);
  $('#cards').append(btn);
}
makeCard('api', 'OpenAI');
makeCard('discord', 'Discord');
makeCard('qq', 'QQ · OneBot');
function draw() {
  const s = state,
    v = s.values;
  const active = Object.values(s.platforms).filter((x) => x === 'online').length;
  const trouble = Object.values(s.platforms).includes('error');
  const title = s.running
    ? active
      ? ['Sakura 運行中', 'Sakura is online']
      : trouble
        ? ['連線遇到問題', 'Connection issue']
        : ['正在連接平台', 'Connecting…']
    : s.error
      ? ['連線中斷', 'Connection stopped']
      : s.configured
        ? ['準備啟動 Sakura', 'Ready to start']
        : ['歡迎使用 Sakura', 'Welcome to Sakura'];
  const hint = s.running
    ? trouble
      ? ['請檢查權杖及平台權限。', 'Check your tokens and platform permissions.']
      : active
        ? [
            '私訊輸入 !help，確認機器人能收到你的訊息。',
            'Send !help in a direct message to test delivery.',
          ]
        : ['請稍候，或檢查平台的連線設定。', 'Wait a moment or check your platform settings.']
    : s.error
      ? [
          '請先檢查平台權限、網路和金鑰，再重新啟動。',
          'Check permissions, network and keys before restarting.',
        ]
      : s.configured
        ? [
            '設定已儲存。可先檢查連線，再啟動機器人。',
            'Settings saved. Check your connections or start the bot.',
          ]
        : [
            '設定 API 金鑰，連接 Discord 或 QQ，開始和 Sakura 聊天。',
            'Add an API key and connect Discord or QQ to start chatting.',
          ];
  $('#title').textContent = lookup(title);
  $('#summary').textContent = lookup(hint);
  $('#badge').textContent = s.running
    ? active
      ? txt('已上線', 'Online')
      : txt('運行中', 'Running')
    : s.configured
      ? txt('已停止', 'Stopped')
      : txt('尚未設定', 'Setup needed');
  $('#badge').className = 'badge' + (active ? ' good' : '');
  $('#primary span').textContent = s.running
    ? txt('停止運行', 'Stop bot')
    : s.configured
      ? txt('啟動機器人', 'Start bot')
      : txt('開始設定', 'Get started');
  $('#primary use').setAttribute('href', s.running ? '#power' : '#arrow');
  $('#primary').disabled = busy || ended;
  $('#verify').disabled = busy || s.running || !s.configured;
  const words = {
    online: ['已連線', 'Online'],
    error: ['連線失敗', 'Error'],
    connecting: ['連線中', 'Connecting'],
  };
  for (const [id, saved] of [
    ['api', s.saved.OPENAI_API_KEY],
    ['discord', s.saved.DISCORD_TOKEN],
    ['qq', s.saved.ONEBOT_TOKEN],
  ]) {
    const card = $('#card-' + id);
    const phase = s.platforms[id];
    const badge = card.querySelector('.state');
    badge.textContent = words[phase]
      ? lookup(words[phase])
      : saved
        ? txt('已設定', 'Configured')
        : txt('未設定', 'Not set');
    badge.className = 'state' + (phase === 'online' ? ' good' : phase === 'error' ? ' bad' : '');
    const description =
      id === 'api'
        ? v.SAKURA_MODEL
        : id === 'discord'
          ? saved
            ? v.DISCORD_CHANNEL_IDS
              ? txt('私訊與指定頻道', 'DMs and channels')
              : txt('僅限私訊', 'DMs only')
            : txt('連接機器人帳號', 'Connect a bot account')
          : saved
            ? v.QQ_GROUP_IDS
              ? txt('好友與指定群組', 'Friends and groups')
              : txt('僅限好友', 'Friends only')
            : txt('本機 WebSocket', 'Local WebSocket');
    card.querySelector('small').textContent = description;
  }
  const n = s.uptime;
  $('#uptime').textContent = [Math.floor(n / 3600), Math.floor(n / 60) % 60, n % 60]
    .map((x) => String(x).padStart(2, '0'))
    .join(':');
  $('#dc').textContent = s.counts.discord;
  $('#qc').textContent = s.counts.qq;
  $('#media').replaceChildren(
    ...[
      ['ENABLE_IMAGES', '圖片', 'Image'],
      ['ENABLE_VOICE', '語音', 'Voice'],
    ].map(([k, z, e]) => {
      const on = v[k] === '1';
      return make(
        'span',
        'chip' + (on ? ' on' : ''),
        txt(z + ' ' + (on ? '開' : '關'), e + ' ' + (on ? 'on' : 'off')),
      );
    }),
  );
}
const fields = [
  [
    'api',
    ['OpenAI 與人格', 'OpenAI & personality'],
    [
      'API 另計費。留空的人格欄位會使用 Sakura 預設個性。',
      'API usage is billed separately. An empty persona uses the default character.',
    ],
    [
      ['OPENAI_API_KEY', 'API 金鑰', 'API key', 'OpenAI API key'],
      ['SAKURA_MODEL', '對話與圖片模型', 'Chat and vision model'],
      ['SAKURA_PERSONA', '自訂人格', 'Custom personality', 'Sakura'],
      ['SAKURA_AUDIO_MODEL', '語音模型', 'Audio model'],
      ['SAKURA_VOICE', '音色', 'Voice'],
      ['ENABLE_IMAGES', '啟用圖片理解', 'Enable image input'],
      ['ENABLE_VOICE', '啟用 AI 語音回覆', 'Enable AI voice replies'],
    ],
  ],
  [
    'discord',
    ['Discord', 'Discord'],
    [
      '啟用 Message Content Intent。填入機器人權杖和你的使用者 ID。頻道留空只收私訊。',
      'Enable Message Content Intent. Add the bot token and your user ID. Leave channels empty for DMs only.',
    ],
    [
      ['DISCORD_TOKEN', '機器人權杖', 'Bot token', 'Discord bot token'],
      ['DISCORD_USER_IDS', '允許的使用者 ID', 'Allowed user IDs', '12345,67890'],
      ['DISCORD_CHANNEL_IDS', '允許的頻道 ID', 'Allowed channel IDs', ''],
    ],
  ],
  [
    'qq',
    ['QQ · OneBot 11', 'QQ · OneBot 11'],
    [
      '使用本機正向 WebSocket 及陣列格式。群組留空只收好友私訊。移除設定時請同時清除網址和權杖。',
      'Use a local forward WebSocket in array mode. Empty groups allow friend DMs only. Remove both URL and token to disconnect.',
    ],
    [
      ['ONEBOT_URL', 'WebSocket 網址', 'WebSocket URL', 'ws://127.0.0.1:3001/'],
      ['ONEBOT_TOKEN', '連線權杖', 'Access token', 'OneBot token'],
      ['QQ_USER_IDS', '允許的 QQ 號碼', 'Allowed QQ user IDs', '12345,67890'],
      ['QQ_GROUP_IDS', '允許的群組號碼', 'Allowed group IDs', ''],
    ],
  ],
];
function buildForm() {
  const s = state;
  dirty = false;
  $('#fields').replaceChildren();
  $('#lock').hidden = !s.running && !s.locked.length;
  $('#lock').textContent = s.running
    ? txt('請回總覽停止機器人後再編輯。', 'Stop the bot on Overview to edit settings.')
    : txt('部分欄位由系統環境變數管理。', 'Some fields are controlled by environment variables.');
  $('#save').disabled = s.running || busy;
  fields.forEach(([id, title, help, entries]) => {
    const box = make('div', 'formGroup');
    box.id = 'group-' + id;
    const h = make('h2'),
      mark = make('div', 'icon ' + id);
    mark.append(icon(id));
    h.append(mark, lookup(title));
    const inputs = make('div', 'inputs');
    entries.forEach(([name, zh, en, hint]) => {
      const key = name in s.saved,
        flag = name.startsWith('ENABLE');
      const wrap = make('div'),
        label = make('label', flag ? 'tick' : '', txt(zh, en));
      const input = make('input');
      input.id = name;
      input.name = name;
      input.disabled = s.running || s.locked.includes(name);
      input.maxLength = 2048;
      if (flag) {
        input.type = 'checkbox';
        input.checked = s.values[name] === '1';
      } else if (key) {
        input.type = 'password';
        input.autocomplete = 'new-password';
        input.placeholder = s.saved[name]
          ? txt('已儲存 · 留空保留', 'Saved · Leave blank to keep')
          : hint;
        if (s.saved[name]) {
          const clear = make(
            'label',
            'tick erase',
            txt('移除此金鑰或權杖', 'Remove saved credential'),
          );
          const cb = make('input');
          cb.type = 'checkbox';
          cb.id = 'clear-' + name;
          cb.disabled = input.disabled;
          cb.onchange = () => {
            input.disabled = cb.checked;
            if (cb.checked) input.value = '';
          };
          clear.prepend(cb);
          wrap.append(clear);
        }
      } else {
        input.value = s.values[name];
        input.placeholder = hint || '';
      }
      label.append(input);
      wrap.prepend(label);
      inputs.append(wrap);
    });
    box.append(h, inputs, make('p', '', lookup(help)));
    $('#fields').append(box);
  });
}
function changes() {
  const patch = {};
  for (const [k, old] of Object.entries(state.values)) {
    const el = document.getElementById(k);
    const value = el.type === 'checkbox' ? (el.checked ? '1' : '0') : el.value.trim();
    if (!el.disabled && value !== old) patch[k] = value;
  }
  for (const k of Object.keys(state.saved)) {
    const el = document.getElementById(k);
    if ($('#clear-' + k)?.checked) patch[k] = '';
    else if (!el.disabled && el.value.trim()) patch[k] = el.value.trim();
  }
  return patch;
}
function guide() {
  const commands = [
    ['!help', '列出所有指令，不呼叫模型。', 'List commands locally.'],
    [
      '!s Hello',
      '在允許的群組或頻道聊天。私訊可直接輸入。',
      'Chat in an allowed group or channel. DMs need no prefix.',
    ],
    ['!voice Hello', '產生一小段 AI 語音和文字。', 'Generate a short spoken reply and transcript.'],
    [
      '!remember …',
      '私訊儲存一筆筆記，每個帳號最多五筆。',
      'Save a note via DM. Five notes per account.',
    ],
    [
      '!link → !link CODE',
      '在自己另一個平台的私訊輸入配對碼，五分鐘內有效。',
      'Enter the code in a DM from your other account within five minutes.',
    ],
    ['!memory · !status', '在私訊查看筆記或配對狀態。', 'See notes or pairing status in DMs.'],
    [
      '!forget 1',
      '刪除自己的第一筆筆記。省略編號會刪除自己的全部筆記。',
      'Delete your first note. Omit the number to delete all your own notes.',
    ],
    ['!unlink', '解除配對，保留各自的筆記。', 'Unlink accounts and keep separate notes.'],
    ['!clear', '清除此處的短期對話。', 'Clear your recent context in this room.'],
  ];
  $('#commands').replaceChildren(...commands.map(([c, z, e]) => row(c, txt(z, e))));
}
function row(title, detail) {
  const el = make('div', 'row');
  el.append(make('b', '', title), make('span', '', detail));
  return el;
}
function connections(result) {
  const labels = {
    ok: ['通過', 'OK'],
    skipped: ['未設定', 'Not set'],
    auth: ['請檢查權杖或權限', 'Check access'],
    unavailable: ['無法連接', 'Unavailable'],
    timeout: ['逾時', 'Timeout'],
    model: ['請檢查模型', 'Check model'],
  };
  $('#checks').textContent =
    ['openai', 'discord', 'qq']
      .map((k, i) => ['OpenAI', 'Discord', 'QQ'][i] + ' · ' + lookup(labels[result[k]]))
      .join('　 /　 ') +
    txt(
      '\n只檢查模型清單與機器人身分。尚未測試實際對話。',
      '\nChecks model visibility and bot identity only. No messages sent.',
    );
}
let pending = false;
async function refresh() {
  if (ended || busy || pending) return;
  pending = true;
  try {
    const s = await api('state');
    if (busy || ended) return;
    const rebuild = !state || state.running !== s.running;
    state = s;
    draw();
    alertBox();
    if (rebuild && !dirty) buildForm();
  } catch (e) {
    alertBox(
      e instanceof TypeError
        ? txt('面板已離線，請重新啟動 Sakura。', 'Panel offline. Restart Sakura.')
        : e.message,
    );
    $('#primary').disabled = true;
  } finally {
    pending = false;
  }
}
async function act(action, body = {}) {
  if (busy || ended) return;
  busy = true;
  if (state) draw();
  $('#save').disabled = true;
  if (action === 'verify') {
    $('#checks').hidden = false;
    $('#checks').textContent = txt('正在檢查連線…', 'Checking connections…');
  }
  try {
    const result = await api(action, body);
    if (action === 'verify') {
      connections(result);
      return;
    }
    if (action === 'demo') {
      const lines = [
        ['Discord · DM', txt('儲存偏好「我喜歡抹茶」。', 'Save a note about liking matcha.')],
      ];
      const names = [
        ['配對前', 'Before pairing'],
        ['配對後', 'Linked DM'],
        ['群組', 'Group chat'],
        ['解除配對', 'Unlinked'],
      ];
      ['before', 'paired', 'group', 'after'].forEach((k, i) =>
        lines.push([
          'QQ · ' + lookup(names[i]),
          result[k]
            ? txt('讀得到抹茶筆記', 'Can read the matcha note')
            : txt('看不到私人筆記', 'No private note visible'),
        ]),
      );
      $('#timeline').replaceChildren(...lines.map((a) => row(...a)));
      $('#preview').showModal();
      return;
    }
    if (action === 'quit') {
      ended = true;
      sessionStorage.removeItem('panel');
      $('main').replaceChildren(
        make(
          'h2',
          '',
          txt('Sakura 已關閉，可以關閉分頁了。', 'Sakura has stopped. You may close this tab.'),
        ),
      );
      $('header').hidden = true;
      return;
    }
    state = result;
    dirty = false;
    $('#checks').hidden = true;
    go('home');
    if (action === 'save')
      toast(txt('已儲存設定，尚未連線。', 'Settings saved. No connection started.'));
  } catch (e) {
    if (action === 'verify') $('#checks').hidden = true;
    toast(e instanceof TypeError ? txt('無法連接面板。', 'Panel unavailable.') : e.message);
  } finally {
    busy = false;
    if (state && !ended) {
      draw();
      $('#save').disabled = state.running;
    }
  }
}
all('[data-tab]').forEach(
  (btn) =>
    (btn.onclick = () => {
      if (page !== btn.dataset.tab) go(btn.dataset.tab);
    }),
);
$('#language').onclick = () => {
  if (dirty) {
    toast(txt('請先儲存或還原變更。', 'Save or discard changes first.'));
    return;
  }
  english = !english;
  sessionStorage.setItem('lang', english ? 'en' : 'zh');
  translate();
  guide();
  $('#checks').hidden = true;
  if (state) {
    buildForm();
    draw();
  }
};
$('form').oninput = () => {
  dirty = true;
};
$('form').onsubmit = (e) => {
  e.preventDefault();
  act('save', changes());
};
$('#discard').onclick = () => buildForm();
$('#primary').onclick = () =>
  state.running ? act('stop') : state.configured ? act('start') : go('config');
$('#verify').onclick = () => act('verify');
$('#demo').onclick = () => act('demo');
$('#done').onclick = $('#dismiss').onclick = () => $('#preview').close();
$('#exit').onclick = () => {
  if (
    confirm(
      txt(
        '停止機器人並關閉面板？未儲存的設定將會捨棄。',
        'Stop Sakura and close the panel? Unsaved changes will be lost.',
      ),
    )
  )
    act('quit');
};
translate();
guide();
refresh();
setInterval(refresh, 3000);
