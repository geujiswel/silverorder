const API = {
  bootstrap: "/api/bootstrap",
  start: "/api/session/start",
  event: "/api/session/event",
  complete: "/api/session/complete",
  recommendations: "/api/recommendations",
  stats: "/api/stats"
};

const HELP_TEXTS = {
  order_type: {
    title: "매장/포장 선택",
    text: "미션에서 '매장'인지 '포장'인지 먼저 확인하세요. 가져가면 포장, 가게 안에서 먹으면 매장입니다."
  },
  category: {
    title: "메뉴 종류 선택",
    text: "버거, 세트, 사이드, 음료, 디저트 중 필요한 종류를 하나만 선택하세요. 처음부터 모든 버튼을 보지 않아도 됩니다."
  },
  menu: {
    title: "메뉴 고르기",
    text: "미션에 적힌 메뉴 이름과 같은 카드를 누르세요. 사진보다 메뉴 이름을 먼저 확인하는 것이 안전합니다."
  },
  option: {
    title: "옵션 선택",
    text: "세트는 음료와 사이드를 고르는 단계가 있습니다. 미션에 음료나 사이드가 지정되어 있으면 그대로 선택하세요."
  },
  cart: {
    title: "장바구니 확인",
    text: "결제 전에 메뉴 이름, 수량, 옵션을 확인하세요. 수량이 다르면 + 또는 - 버튼으로 고칩니다."
  },
  payment: {
    title: "결제 방법 선택",
    text: "미션에 적힌 결제 방법을 선택하세요. 실제 결제가 아니라 연습 기록만 저장됩니다."
  }
};

const PAYMENT_METHODS = [
  { label: "카드 결제", desc: "카드 단말기에 꽂거나 대는 상황을 연습합니다." },
  { label: "현금 결제", desc: "직원에게 현금 결제를 요청하는 상황을 연습합니다." },
  { label: "모바일 결제", desc: "휴대폰 간편결제를 선택하는 상황을 연습합니다." },
  { label: "직원 도움 요청", desc: "혼자 진행하기 어려울 때 도움을 요청합니다." }
];

const PREF_KEY = "silverorder_training_preferences_v2";

const state = {
  csrfToken: "",
  catalog: null,
  stages: [],
  profile: null,
  weakness: null,
  stepLabels: {},
  sessionId: "",
  activeStage: null,
  currentCategory: "burger",
  orderType: "",
  cart: [],
  selectedMenu: null,
  selectedOptions: { type: "단품", drink: "", side: "" },
  startTime: 0,
  lastStep: "home",
  lastStepAt: Date.now(),
  timings: [],
  events: [],
  recommendation: null,
  submitting: false,
  preferences: {
    largeText: false,
    voice: true,
    seniorMode: true
  }
};

const dom = {
  pages: document.querySelectorAll(".page"),
  homePage: document.getElementById("homePage"),
  practicePage: document.getElementById("practicePage"),
  resultPage: document.getElementById("resultPage"),
  serverStatus: document.getElementById("serverStatus"),
  goHomeBtn: document.getElementById("goHomeBtn"),
  homeTopBtn: document.getElementById("homeTopBtn"),
  practiceHomeBtn: document.getElementById("practiceHomeBtn"),
  openSettingsBtn: document.getElementById("openSettingsBtn"),
  startStageBtn: document.getElementById("startStageBtn"),
  weakPracticeBtn: document.getElementById("weakPracticeBtn"),
  profileLevel: document.getElementById("profileLevel"),
  profileXp: document.getElementById("profileXp"),
  profileStage: document.getElementById("profileStage"),
  profileSummary: document.getElementById("profileSummary"),
  xpFill: document.getElementById("xpFill"),
  weakReason: document.getElementById("weakReason"),
  weakDetail: document.getElementById("weakDetail"),
  missionTitle: document.getElementById("missionTitle"),
  missionGuide: document.getElementById("missionGuide"),
  missionList: document.getElementById("missionList"),
  missionTarget: document.getElementById("missionTarget"),
  missionPayment: document.getElementById("missionPayment"),
  missionOrderType: document.getElementById("missionOrderType"),
  stepStatus: document.getElementById("stepStatus"),
  practiceTopHint: document.getElementById("practiceTopHint"),
  changeOrderTypeBtn: document.getElementById("changeOrderTypeBtn"),
  practiceHelpBtn: document.getElementById("practiceHelpBtn"),
  categoryTitle: document.getElementById("categoryTitle"),
  categoryGuide: document.getElementById("categoryGuide"),
  openCategoryBtn: document.getElementById("openCategoryBtn"),
  menuGrid: document.getElementById("menuGrid"),
  cartState: document.getElementById("cartState"),
  cartList: document.getElementById("cartList"),
  cartCount: document.getElementById("cartCount"),
  cartTotal: document.getElementById("cartTotal"),
  clearCartBtn: document.getElementById("clearCartBtn"),
  openPaymentBtn: document.getElementById("openPaymentBtn"),
  resultMascot: document.getElementById("resultMascot"),
  resultTitle: document.getElementById("resultTitle"),
  resultSummary: document.getElementById("resultSummary"),
  resultScore: document.getElementById("resultScore"),
  resultXp: document.getElementById("resultXp"),
  resultTime: document.getElementById("resultTime"),
  mistakeList: document.getElementById("mistakeList"),
  retryStageBtn: document.getElementById("retryStageBtn"),
  recommendedStageBtn: document.getElementById("recommendedStageBtn"),
  resultHomeBtn: document.getElementById("resultHomeBtn"),
  choiceModal: document.getElementById("choiceModal"),
  choiceKicker: document.getElementById("choiceKicker"),
  choiceTitle: document.getElementById("choiceTitle"),
  choiceDesc: document.getElementById("choiceDesc"),
  choiceList: document.getElementById("choiceList"),
  closeChoiceBtn: document.getElementById("closeChoiceBtn"),
  menuModal: document.getElementById("menuModal"),
  closeMenuBtn: document.getElementById("closeMenuBtn"),
  menuModalTitle: document.getElementById("menuModalTitle"),
  menuModalDesc: document.getElementById("menuModalDesc"),
  optionImage: document.getElementById("optionImage"),
  optionName: document.getElementById("optionName"),
  optionDesc: document.getElementById("optionDesc"),
  optionControls: document.getElementById("optionControls"),
  optionTotal: document.getElementById("optionTotal"),
  cancelMenuBtn: document.getElementById("cancelMenuBtn"),
  addCartBtn: document.getElementById("addCartBtn"),
  paymentModal: document.getElementById("paymentModal"),
  closePaymentBtn: document.getElementById("closePaymentBtn"),
  paymentSummary: document.getElementById("paymentSummary"),
  paymentChoices: document.getElementById("paymentChoices"),
  helpModal: document.getElementById("helpModal"),
  closeHelpBtn: document.getElementById("closeHelpBtn"),
  helpTopics: document.getElementById("helpTopics"),
  helpResultTitle: document.getElementById("helpResultTitle"),
  helpResultText: document.getElementById("helpResultText"),
  settingsModal: document.getElementById("settingsModal"),
  closeSettingsBtn: document.getElementById("closeSettingsBtn"),
  toggleLargeTextBtn: document.getElementById("toggleLargeTextBtn"),
  toggleVoiceBtn: document.getElementById("toggleVoiceBtn"),
  toggleSeniorModeBtn: document.getElementById("toggleSeniorModeBtn"),
  openStatsBtn: document.getElementById("openStatsBtn"),
  settingsHomeBtn: document.getElementById("settingsHomeBtn"),
  statsBox: document.getElementById("statsBox"),
  toast: document.getElementById("toast")
};

function el(tag, options = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(options).forEach(([key, value]) => {
    if (key === "className") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key === "disabled") node.disabled = Boolean(value);
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2).toLowerCase(), value);
    else node.setAttribute(key, value);
  });
  children.forEach((child) => node.append(child));
  return node;
}

function won(value) {
  return Number(value || 0).toLocaleString("ko-KR") + "원";
}

function formatSeconds(msOrSeconds) {
  const seconds = Math.max(0, Math.round(Number(msOrSeconds || 0) / (msOrSeconds > 1000 ? 1000 : 1)));
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  return minutes ? `${minutes}분 ${rest}초` : `${rest}초`;
}

function showToast(message) {
  dom.toast.textContent = message;
  dom.toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => dom.toast.classList.remove("show"), 2200);
}

function speak(text) {
  if (!state.preferences.voice || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "ko-KR";
  utterance.rate = 0.92;
  utterance.pitch = 1;
  window.speechSynthesis.speak(utterance);
}

function loadPreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem(PREF_KEY) || "null");
    if (saved && typeof saved === "object") {
      state.preferences.largeText = saved.largeText === true;
      state.preferences.voice = saved.voice !== false;
      state.preferences.seniorMode = saved.seniorMode !== false;
    }
  } catch (error) {
    console.warn("환경 설정 로드 실패", error);
  }
}

function savePreferences() {
  localStorage.setItem(PREF_KEY, JSON.stringify(state.preferences));
}

function applyPreferences() {
  document.body.classList.toggle("large-text", state.preferences.largeText);
  document.body.classList.toggle("senior-mode", state.preferences.seniorMode);
  dom.toggleLargeTextBtn.textContent = state.preferences.largeText ? "큰 글씨 끄기" : "큰 글씨 켜기";
  dom.toggleVoiceBtn.textContent = state.preferences.voice ? "음성 안내 끄기" : "음성 안내 켜기";
  dom.toggleSeniorModeBtn.textContent = state.preferences.seniorMode ? "어르신 모드 끄기" : "어르신 모드 켜기";
}

async function api(url, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("Accept", "application/json");
  if (options.body) headers.set("Content-Type", "application/json");
  if (state.csrfToken && options.method && options.method !== "GET") headers.set("X-CSRF-Token", state.csrfToken);
  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || data.ok === false) {
    throw new Error(data.error || `요청 실패: ${response.status}`);
  }
  return data;
}

function goPage(pageId) {
  dom.pages.forEach((page) => page.classList.remove("active"));
  const target = document.getElementById(pageId);
  if (!target) {
    console.error(`존재하지 않는 페이지: ${pageId}`);
    return;
  }
  target.classList.add("active");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function elapsedMs() {
  return state.startTime ? Date.now() - state.startTime : 0;
}

function transitionStep(toStep) {
  const now = Date.now();
  const duration = Math.max(0, now - state.lastStepAt);
  if (state.lastStep && state.lastStep !== toStep) {
    state.timings.push({ from: state.lastStep, to: toStep, durationMs: duration });
  }
  state.lastStep = toStep;
  state.lastStepAt = now;
  const label = state.stepLabels[toStep] || toStep;
  dom.stepStatus.textContent = `현재 단계: ${label}`;
  if (dom.practiceTopHint) {
    const order = state.activeStage ? `미션: ${state.activeStage.order_type} · ${state.activeStage.payment_method}` : "미션을 선택하세요";
    dom.practiceTopHint.textContent = `${order} / 현재 단계: ${label}`;
  }
}

async function recordEvent(event, step, detail = {}) {
  const entry = { event, step, detail, elapsedMs: elapsedMs() };
  state.events.push(entry);
  if (!state.csrfToken) return;
  try {
    await api(API.event, {
      method: "POST",
      body: JSON.stringify({ sessionId: state.sessionId, ...entry })
    });
  } catch (error) {
    console.warn("이벤트 저장 실패", error);
  }
}

function renderProfile() {
  const profile = state.profile || { xp: 0, level: 1, current_stage: 1, total_sessions: 0, success_sessions: 0, next_level_xp: 120 };
  dom.profileLevel.textContent = `Lv. ${profile.level}`;
  dom.profileXp.textContent = `${profile.xp} XP`;
  dom.profileStage.textContent = `Stage ${profile.current_stage}`;
  dom.profileSummary.textContent = `총 ${profile.total_sessions}회 연습, 성공 ${profile.success_sessions}회. 다음 레벨까지 ${Math.max(0, profile.next_level_xp - profile.xp)} XP 남았습니다.`;
  const prevLevelXp = previousLevelXp(profile.level);
  const denom = Math.max(1, profile.next_level_xp - prevLevelXp);
  const percent = Math.max(0, Math.min(100, ((profile.xp - prevLevelXp) / denom) * 100));
  dom.xpFill.style.width = `${percent}%`;
}

function previousLevelXp(level) {
  const thresholds = [0, 120, 300, 560, 900, 1320, 1850, 2500, 3300, 4300];
  return thresholds[Math.max(0, Math.min(thresholds.length - 1, Number(level || 1) - 1))] || 0;
}

function renderWeakness() {
  const weakness = state.weakness;
  if (!weakness) return;
  dom.weakReason.textContent = weakness.reason || "아직 충분한 기록이 없습니다.";
  const slow = weakness.slow_steps && weakness.slow_steps[0];
  const mistake = weakness.top_mistakes && weakness.top_mistakes[0];
  if (mistake) {
    dom.weakDetail.textContent = `${state.stepLabels[mistake.step] || mistake.step} 단계에서 ${mistake.count}회 문제가 기록되었습니다.`;
  } else if (slow) {
    dom.weakDetail.textContent = `${state.stepLabels[slow.step] || slow.step} 단계 평균 시간이 ${formatSeconds(Number(slow.avg_ms || 0))}입니다.`;
  } else {
    dom.weakDetail.textContent = "스테이지를 완료하면 실수와 단계별 시간이 자동 분석됩니다.";
  }
}

function renderHome() {
  renderProfile();
  renderWeakness();
}

function objectiveLines(stage) {
  if (!stage || !Array.isArray(stage.objectives)) return [];
  return stage.objectives.map((objective) => {
    const menu = state.catalog.menus.find((item) => item.id === objective.menu_id);
    const name = menu ? menu.name : `메뉴 ${objective.menu_id}`;
    const opts = objective.options || {};
    const optText = [opts.type, opts.drink, opts.side].filter(Boolean).join(" / ");
    return `${name} ${objective.qty || 1}개${optText ? ` (${optText})` : ""}`;
  });
}

function renderMission() {
  const stage = state.activeStage;
  if (!stage) return;
  dom.missionTitle.textContent = `Stage ${stage.id}. ${stage.title}`;
  dom.missionGuide.textContent = `먼저 '${stage.order_type}'을 선택하세요. ${stage.guide}`;
  dom.missionList.replaceChildren();
  dom.missionList.append(el("div", { className: "mission-priority", text: `1. 주문 방식: ${stage.order_type}` }));
  objectiveLines(stage).forEach((line, index) => {
    dom.missionList.append(el("div", { className: "mission-item", text: `${index + 2}. ${line}` }));
  });
  dom.missionList.append(el("div", { className: "mission-priority secondary", text: `마지막 결제: ${stage.payment_method}` }));
  dom.missionTarget.textContent = `목표 시간: ${stage.target_seconds}초`;
  dom.missionPayment.textContent = `결제: ${stage.payment_method}`;
  dom.missionOrderType.textContent = `먼저 선택: ${stage.order_type}`;
  dom.cartState.textContent = `선택한 주문 방식: ${state.orderType || "아직 선택 안 함"}`;
  if (dom.practiceTopHint) dom.practiceTopHint.textContent = `미션: 먼저 ${stage.order_type} 선택 · 결제 ${stage.payment_method}`;
}

function currentCategory() {
  return state.catalog.categories.find((category) => category.key === state.currentCategory) || state.catalog.categories[0];
}

function renderCategory() {
  const category = currentCategory();
  dom.categoryTitle.textContent = `현재 메뉴 종류: ${category.label}`;
  dom.categoryGuide.textContent = category.guide || "메뉴를 선택하세요.";
  renderMenus();
}

function renderMenus() {
  dom.menuGrid.replaceChildren();
  const menus = state.catalog.menus.filter((item) => item.category === state.currentCategory);
  menus.forEach((item) => {
    const img = el("img", { src: item.image, alt: item.name });
    const card = el("button", {
      className: `menu-card${item.recommended ? " recommended" : ""}`,
      type: "button",
      onclick: () => openMenu(item)
    }, [
      el("div", {}, [
        el("div", { className: "menu-img-box" }, [img]),
        el("div", { className: "menu-name", text: item.name }),
        el("div", { className: "menu-desc", text: item.desc })
      ]),
      el("div", { className: "menu-price", text: won(item.price) })
    ]);
    dom.menuGrid.append(card);
  });
}

function optionText(options) {
  const parts = [options.type, options.drink, options.side].filter(Boolean);
  return parts.length ? parts.join(" / ") : "옵션 없음";
}

function renderCart() {
  dom.cartList.replaceChildren();
  let count = 0;
  let total = 0;
  if (state.cart.length === 0) {
    dom.cartList.append(el("div", { className: "empty-cart", text: "아직 담은 메뉴가 없습니다. 메뉴를 눌러 장바구니에 담아보세요." }));
  } else {
    state.cart.forEach((item) => {
      count += item.qty;
      total += item.unitTotal * item.qty;
      const row = el("div", { className: "cart-item" }, [
        el("div", { className: "cart-item-top" }, [
          el("div", {}, [
            el("div", { className: "cart-item-name", text: item.name }),
            el("div", { className: "cart-item-option", text: optionText(item.options) })
          ]),
          el("div", { className: "cart-item-price", text: won(item.unitTotal * item.qty) })
        ]),
        el("div", { className: "qty-row" }, [
          el("div", { className: "qty-controls" }, [
            el("button", { className: "qty-btn", type: "button", text: "-", onclick: () => changeQty(item.id, -1) }),
            el("strong", { text: String(item.qty) }),
            el("button", { className: "qty-btn", type: "button", text: "+", onclick: () => changeQty(item.id, 1) })
          ]),
          el("button", { className: "remove-btn", type: "button", text: "삭제", onclick: () => removeItem(item.id) })
        ])
      ]);
      dom.cartList.append(row);
    });
  }
  dom.cartCount.textContent = `${count}개`;
  dom.cartTotal.textContent = won(total);
  dom.openPaymentBtn.disabled = state.cart.length === 0 || !state.orderType || !state.sessionId;
}

function getOptionExtra(kind, value) {
  const option = state.catalog.options[kind].find((item) => item.value === value);
  return option ? Number(option.extra || 0) : 0;
}

function calculateSelectedTotal() {
  if (!state.selectedMenu) return 0;
  let extra = 0;
  if (state.selectedMenu.category === "burger" && state.selectedOptions.type === "세트") {
    extra += getOptionExtra("types", "세트");
  }
  if (state.selectedOptions.drink) extra += getOptionExtra("drinks", state.selectedOptions.drink);
  if (state.selectedOptions.side) extra += getOptionExtra("sides", state.selectedOptions.side);
  return Number(state.selectedMenu.price) + extra;
}

function openModal(modal) {
  modal.hidden = false;
  const focusable = modal.querySelector("button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])");
  if (focusable) focusable.focus();
}

function closeModal(modal) {
  if (modal) modal.hidden = true;
}

function closeAllModals() {
  [dom.choiceModal, dom.menuModal, dom.paymentModal, dom.helpModal, dom.settingsModal].forEach(closeModal);
}

function returnHome({ ask = true } = {}) {
  if (ask && state.sessionId && state.lastStep !== "finish" && document.getElementById("practicePage").classList.contains("active")) {
    const ok = confirm("진행 중인 연습을 나가고 처음 화면으로 이동할까요? 현재 주문은 결과로 저장되지 않습니다.");
    if (!ok) return;
    recordEvent("use_help", "home", { action: "leave_practice" });
  }
  closeAllModals();
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  goPage("homePage");
  renderHome();
}

function openChoice({ kicker, title, desc, choices, notice }) {
  dom.choiceKicker.textContent = kicker || "선택";
  dom.choiceTitle.textContent = title;
  dom.choiceDesc.textContent = desc || "필요한 항목을 선택하세요.";
  dom.choiceList.replaceChildren();
  if (notice) {
    dom.choiceList.append(el("div", { className: "target-notice", text: notice }));
  }
  choices.forEach((choice) => {
    const button = el("button", {
      className: `choice-option${choice.locked ? " locked" : ""}${choice.recommended ? " recommended" : ""}`,
      type: "button",
      disabled: choice.locked,
      onclick: choice.onClick
    }, [
      el("div", {}, [
        el("strong", { text: choice.label }),
        el("small", { text: choice.desc || "" })
      ]),
      el("span", { className: "tag", text: choice.tag || "선택" })
    ]);
    dom.choiceList.append(button);
  });
  openModal(dom.choiceModal);
}

function openStageModal() {
  recordEvent("open_stage_modal", "stage");
  const unlocked = new Set((state.profile && state.profile.unlocked_stage_ids) || []);
  const choices = state.stages.map((stage) => ({
    label: `Stage ${stage.id}. ${stage.title}`,
    desc: `먼저 ${stage.order_type} 선택 · ${stage.objectives_text} · ${stage.payment_method} · 목표 ${stage.target_seconds}초 · 보상 ${stage.xp}XP`,
    tag: unlocked.has(stage.id) || stage.unlocked ? stage.order_type : `Lv.${stage.level_required} 필요`,
    locked: !(unlocked.has(stage.id) || stage.unlocked),
    onClick: () => {
      closeModal(dom.choiceModal);
      startSession(stage);
    }
  }));
  openChoice({
    kicker: "스테이지",
    title: "연습할 스테이지를 선택하세요",
    desc: "카드에 표시된 '먼저 매장/포장'을 확인한 뒤 시작하세요.",
    notice: "중요: 스테이지마다 매장/포장이 다릅니다. 시작 전에 반드시 확인하세요.",
    choices
  });
}

async function startWeakPractice() {
  try {
    const data = await api(API.recommendations);
    state.recommendation = data.stage;
    await startSession(data.stage);
    showToast(data.weakness.reason || "약점 연습을 시작합니다.");
  } catch (error) {
    showToast(error.message);
  } finally {
    state.submitting = false;
  }
}

async function startSession(stage) {
  try {
    const data = await api(API.start, {
      method: "POST",
      body: JSON.stringify({ stageId: stage.id, mode: stage.difficulty })
    });
    state.sessionId = data.sessionId;
    state.activeStage = data.stage;
    state.orderType = "";
    state.cart = [];
    state.currentCategory = firstNeededCategory(data.stage) || "burger";
    state.startTime = Date.now();
    state.lastStep = "stage";
    state.lastStepAt = Date.now();
    state.timings = [];
    state.events = [];
    state.submitting = false;
    goPage("practicePage");
    renderMission();
    renderCategory();
    renderCart();
    speak(`${data.stage.title} 연습을 시작합니다. 먼저 주문 방식을 선택하세요.`);
    chooseOrderTypeModal();
  } catch (error) {
    showToast(error.message);
  }
}

function firstNeededCategory(stage) {
  const first = stage.objectives && stage.objectives[0];
  if (!first) return "burger";
  const menu = state.catalog.menus.find((item) => item.id === first.menu_id);
  return menu ? menu.category : "burger";
}

function chooseOrderTypeModal() {
  transitionStep("order_type");
  const target = state.activeStage ? state.activeStage.order_type : "미션 확인";
  openChoice({
    kicker: "1단계",
    title: `이번 미션은 '${target}'입니다`,
    desc: "아래에서 미션과 같은 주문 방식을 선택하세요.",
    notice: `먼저 선택해야 할 주문 방식: ${target}`,
    choices: [
      { label: "매장 식사", desc: "가게 안에서 먹는 주문입니다.", tag: target === "매장" ? "미션 정답" : "다른 선택", recommended: target === "매장", onClick: () => chooseOrderType("매장") },
      { label: "포장", desc: "가져가서 먹는 주문입니다.", tag: target === "포장" ? "미션 정답" : "다른 선택", recommended: target === "포장", onClick: () => chooseOrderType("포장") }
    ]
  });
}

function chooseOrderType(value) {
  state.orderType = value;
  closeModal(dom.choiceModal);
  dom.cartState.textContent = `선택한 주문 방식: ${value}`;
  renderMission();
  renderCart();
  const isTarget = state.activeStage && value === state.activeStage.order_type;
  recordEvent("choose_order_type", "order_type", { orderType: value, expected: state.activeStage ? state.activeStage.order_type : "" });
  transitionStep("category");
  if (isTarget) {
    showToast(`${value} 주문으로 진행합니다.`);
    speak(`${value} 주문으로 진행합니다. 메뉴 종류 선택 버튼을 눌러주세요.`);
  } else {
    showToast(`미션은 ${state.activeStage.order_type}입니다. 이 선택은 결과에서 실수로 기록됩니다.`);
    speak(`미션은 ${state.activeStage.order_type}입니다. 다음에는 미션 안내를 먼저 확인해 주세요.`);
  }
}

function openCategoryModal() {
  if (!state.orderType) {
    showToast("먼저 매장/포장을 선택해주세요.");
    chooseOrderTypeModal();
    return;
  }
  transitionStep("category");
  recordEvent("open_category_modal", "category");
  const choices = state.catalog.categories.map((category) => ({
    label: category.label,
    desc: category.guide,
    tag: category.key === state.currentCategory ? "현재" : "보기",
    onClick: () => {
      state.currentCategory = category.key;
      closeModal(dom.choiceModal);
      renderCategory();
      recordEvent("choose_category", "category", { category: category.key });
      transitionStep("menu");
      speak(`${category.label} 메뉴입니다. 원하는 메뉴를 선택하세요.`);
    }
  }));
  openChoice({ kicker: "2단계", title: "메뉴 종류를 선택하세요", desc: "한 번에 한 종류의 메뉴만 보여줍니다.", choices });
}

function openMenu(item) {
  state.selectedMenu = item;
  state.selectedOptions = defaultOptions(item);
  dom.menuModalTitle.textContent = item.name;
  dom.menuModalDesc.textContent = "미션에 맞게 옵션을 선택하세요.";
  dom.optionImage.src = item.image;
  dom.optionImage.alt = item.name;
  dom.optionName.textContent = item.name;
  dom.optionDesc.textContent = item.desc;
  renderOptionControls();
  updateOptionTotal();
  openModal(dom.menuModal);
  recordEvent("open_menu", "menu", { menuId: item.id });
  transitionStep("option");
}

function defaultOptions(item) {
  if (item.category === "set") return { type: "세트", drink: "콜라", side: "감자튀김" };
  if (item.category === "burger") return { type: "단품", drink: "", side: "" };
  return { type: "단품", drink: "", side: "" };
}

function renderOptionControls() {
  dom.optionControls.replaceChildren();
  const item = state.selectedMenu;
  if (!item) return;

  if (item.category === "burger") {
    addOptionGroup("구성 선택", state.catalog.options.types, "type");
    if (state.selectedOptions.type === "세트") {
      if (!state.selectedOptions.drink) state.selectedOptions.drink = "콜라";
      if (!state.selectedOptions.side) state.selectedOptions.side = "감자튀김";
      addOptionGroup("음료 선택", state.catalog.options.drinks, "drink");
      addOptionGroup("사이드 선택", state.catalog.options.sides, "side");
    }
  } else if (item.category === "set") {
    addOptionGroup("구성", [{ value: "세트", label: "세트", extra: 0 }], "type");
    addOptionGroup("음료 선택", state.catalog.options.drinks, "drink");
    addOptionGroup("사이드 선택", state.catalog.options.sides, "side");
  } else {
    dom.optionControls.append(el("div", { className: "option-group" }, [
      el("h3", { text: "추가 옵션 없음" }),
      el("p", { className: "muted", text: "이 메뉴는 바로 장바구니에 담을 수 있습니다." })
    ]));
  }
}

function addOptionGroup(title, options, key) {
  const buttons = el("div", { className: "option-buttons" });
  options.forEach((option) => {
    const selected = state.selectedOptions[key] === option.value;
    buttons.append(el("button", {
      type: "button",
      className: `option-btn${selected ? " selected" : ""}`,
      text: option.label,
      onclick: () => {
        state.selectedOptions[key] = option.value;
        if (key === "type" && option.value === "단품") {
          state.selectedOptions.drink = "";
          state.selectedOptions.side = "";
        }
        if (key === "type" && option.value === "세트") {
          state.selectedOptions.drink = state.selectedOptions.drink || "콜라";
          state.selectedOptions.side = state.selectedOptions.side || "감자튀김";
        }
        recordEvent("choose_option", "option", { key, value: option.value });
        renderOptionControls();
        updateOptionTotal();
      }
    }));
  });
  dom.optionControls.append(el("div", { className: "option-group" }, [el("h3", { text: title }), buttons]));
}

function updateOptionTotal() {
  dom.optionTotal.textContent = `선택 금액: ${won(calculateSelectedTotal())}`;
}

function addSelectedToCart() {
  if (!state.selectedMenu) return;
  const item = {
    id: crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`,
    menuId: state.selectedMenu.id,
    name: state.selectedMenu.name,
    qty: 1,
    unitTotal: calculateSelectedTotal(),
    options: { ...state.selectedOptions }
  };
  state.cart.push(item);
  closeModal(dom.menuModal);
  renderCart();
  recordEvent("add_to_cart", "cart", { menuId: item.menuId, options: item.options });
  transitionStep("cart");
  showToast(`${item.name}을 장바구니에 담았습니다.`);
  speak(`${item.name}을 장바구니에 담았습니다.`);
}

function changeQty(id, diff) {
  const target = state.cart.find((item) => item.id === id);
  if (!target) return;
  target.qty += diff;
  if (target.qty <= 0) {
    state.cart = state.cart.filter((item) => item.id !== id);
  }
  renderCart();
  recordEvent("qty_change", "cart", { id, diff });
}

function removeItem(id) {
  state.cart = state.cart.filter((item) => item.id !== id);
  renderCart();
  recordEvent("remove_from_cart", "cart", { id });
  showToast("선택한 메뉴를 삭제했습니다.");
}

function clearCart() {
  if (state.cart.length === 0) return;
  if (!confirm("장바구니를 모두 비울까요?")) return;
  state.cart = [];
  renderCart();
  recordEvent("clear_cart", "cart");
  showToast("장바구니를 비웠습니다.");
}

function openPaymentModal() {
  if (!state.orderType) {
    showToast("먼저 매장/포장을 선택해주세요.");
    chooseOrderTypeModal();
    return;
  }
  if (state.cart.length === 0) {
    showToast("먼저 메뉴를 담아주세요.");
    return;
  }
  transitionStep("payment");
  recordEvent("open_payment", "payment");
  dom.paymentSummary.replaceChildren();
  const lines = [
    `스테이지: ${state.activeStage.title}`,
    `선택한 주문 방식: ${state.orderType}`,
    `장바구니 총액: ${won(state.cart.reduce((sum, item) => sum + item.unitTotal * item.qty, 0))}`,
    `미션 결제 방법: ${state.activeStage.payment_method}`
  ];
  lines.forEach((line) => dom.paymentSummary.append(el("p", { text: line })));
  dom.paymentChoices.replaceChildren();
  const targetPayment = state.activeStage.payment_method;
  dom.paymentChoices.append(el("div", { className: "target-notice", text: `미션 결제 방법: ${targetPayment}` }));
  PAYMENT_METHODS.forEach((method) => {
    const isTarget = method.label === targetPayment;
    dom.paymentChoices.append(el("button", {
      type: "button",
      className: `choice-option${isTarget ? " recommended" : ""}`,
      onclick: () => completeOrder(method.label)
    }, [
      el("div", {}, [el("strong", { text: method.label }), el("small", { text: method.desc })]),
      el("span", { className: "tag", text: isTarget ? "미션 정답" : "선택" })
    ]));
  });
  openModal(dom.paymentModal);
}

async function completeOrder(paymentMethod) {
  if (state.submitting) return;
  state.submitting = true;
  try {
    closeModal(dom.paymentModal);
    transitionStep("finish");
    const payload = {
      sessionId: state.sessionId,
      orderType: state.orderType,
      paymentMethod,
      elapsedMs: elapsedMs(),
      cart: state.cart.map((item) => ({ menuId: item.menuId, qty: item.qty, options: item.options })),
      timings: state.timings,
      events: state.events
    };
    const result = await api(API.complete, { method: "POST", body: JSON.stringify(payload) });
    renderResult(result);
    goPage("resultPage");
    state.profile = result.profile;
    state.weakness = result.weakness;
    state.recommendation = result.nextRecommendation;
    renderHome();
  } catch (error) {
    showToast(error.message);
  } finally {
    state.submitting = false;
  }
}

function renderResult(result) {
  const success = result.success;
  dom.resultMascot.src = success ? "images/mascot_finish.png" : "images/mascot_question.png";
  dom.resultTitle.textContent = success ? "스테이지 성공!" : "아쉬워요, 다시 연습해봐요";
  dom.resultSummary.textContent = success
    ? `주문번호 ${result.orderId}. 서버가 메뉴, 옵션, 결제 방법을 검증했고 정답으로 처리했습니다.`
    : `주문번호 ${result.orderId}. 틀린 부분을 저장했으니 다음 약점 연습에 반영됩니다.`;
  dom.resultScore.textContent = `${result.score}점`;
  dom.resultXp.textContent = `+${result.xpAwarded} XP`;
  dom.resultTime.textContent = formatSeconds(result.elapsedMs);
  dom.mistakeList.replaceChildren();
  if (!result.mistakes || result.mistakes.length === 0) {
    dom.mistakeList.append(el("div", { className: "mistake-item success", text: "실수 없이 완료했습니다. 다음 스테이지가 열릴 수 있습니다." }));
  } else {
    result.mistakes.forEach((mistake) => {
      const label = state.stepLabels[mistake.step] || mistake.step;
      dom.mistakeList.append(el("div", { className: "mistake-item", text: `[${label}] ${mistake.message}` }));
    });
  }
  speak(success ? "스테이지에 성공했습니다." : "틀린 부분이 저장되었습니다. 다시 연습해봅시다.");
}

function openHelpModal() {
  recordEvent("open_help", "help", { currentStep: state.lastStep });
  dom.helpTopics.replaceChildren();
  Object.entries(HELP_TEXTS).forEach(([key, data]) => {
    dom.helpTopics.append(el("button", {
      type: "button",
      className: "choice-option",
      onclick: () => {
        dom.helpResultTitle.textContent = data.title;
        dom.helpResultText.textContent = data.text;
        recordEvent("use_help", "help", { topic: key });
        speak(data.text);
      }
    }, [
      el("div", {}, [el("strong", { text: data.title }), el("small", { text: data.text })]),
      el("span", { className: "tag", text: "보기" })
    ]));
  });
  openModal(dom.helpModal);
}

async function openStats() {
  try {
    const data = await api(API.stats);
    recordEvent("view_stats", "settings");
    dom.statsBox.hidden = false;
    dom.statsBox.replaceChildren();
    const sessions = data.sessions || {};
    const weakness = data.weakness || {};
    dom.statsBox.append(el("p", { text: `총 연습: ${sessions.count || 0}회 / 성공: ${sessions.successes || 0}회 / 평균 점수: ${sessions.avg_score || 0}점` }));
    dom.statsBox.append(el("p", { text: `현재 약점: ${weakness.reason || "기록 부족"}` }));
    if (Array.isArray(weakness.slow_steps) && weakness.slow_steps.length) {
      const title = el("strong", { text: "오래 걸린 단계" });
      const list = el("ol");
      weakness.slow_steps.slice(0, 4).forEach((row) => {
        list.append(el("li", { text: `${state.stepLabels[row.step] || row.step}: 평균 ${formatSeconds(Number(row.avg_ms || 0))}` }));
      });
      dom.statsBox.append(title, list);
    }
  } catch (error) {
    showToast(error.message);
  }
}

async function refreshBootstrap() {
  const data = await api(API.bootstrap);
  state.csrfToken = data.csrfToken;
  state.catalog = data.catalog;
  state.stages = data.stages;
  state.profile = data.profile;
  state.weakness = data.weakness;
  state.stepLabels = data.stepLabels || {};
  dom.serverStatus.textContent = "보안 백엔드 연결됨";
  dom.serverStatus.classList.add("online");
  renderHome();
}

function bindEvents() {
  dom.goHomeBtn.addEventListener("click", () => returnHome());
  if (dom.homeTopBtn) dom.homeTopBtn.addEventListener("click", () => returnHome());
  if (dom.practiceHomeBtn) dom.practiceHomeBtn.addEventListener("click", () => returnHome());
  if (dom.settingsHomeBtn) dom.settingsHomeBtn.addEventListener("click", () => returnHome({ ask: false }));
  dom.startStageBtn.addEventListener("click", openStageModal);
  dom.weakPracticeBtn.addEventListener("click", startWeakPractice);
  dom.openCategoryBtn.addEventListener("click", openCategoryModal);
  dom.changeOrderTypeBtn.addEventListener("click", chooseOrderTypeModal);
  dom.practiceHelpBtn.addEventListener("click", openHelpModal);
  dom.clearCartBtn.addEventListener("click", clearCart);
  dom.openPaymentBtn.addEventListener("click", openPaymentModal);
  dom.closeChoiceBtn.addEventListener("click", () => closeModal(dom.choiceModal));
  dom.closeMenuBtn.addEventListener("click", () => closeModal(dom.menuModal));
  dom.cancelMenuBtn.addEventListener("click", () => closeModal(dom.menuModal));
  dom.addCartBtn.addEventListener("click", addSelectedToCart);
  dom.closePaymentBtn.addEventListener("click", () => closeModal(dom.paymentModal));
  dom.closeHelpBtn.addEventListener("click", () => closeModal(dom.helpModal));
  dom.openSettingsBtn.addEventListener("click", () => openModal(dom.settingsModal));
  dom.closeSettingsBtn.addEventListener("click", () => closeModal(dom.settingsModal));
  dom.retryStageBtn.addEventListener("click", () => state.activeStage && startSession(state.activeStage));
  dom.recommendedStageBtn.addEventListener("click", () => state.recommendation ? startSession(state.recommendation) : startWeakPractice());
  dom.resultHomeBtn.addEventListener("click", () => returnHome({ ask: false }));
  dom.toggleLargeTextBtn.addEventListener("click", () => {
    state.preferences.largeText = !state.preferences.largeText;
    savePreferences();
    applyPreferences();
    recordEvent("toggle_setting", "settings", { setting: "largeText", value: state.preferences.largeText });
  });
  dom.toggleVoiceBtn.addEventListener("click", () => {
    state.preferences.voice = !state.preferences.voice;
    savePreferences();
    applyPreferences();
    recordEvent("toggle_setting", "settings", { setting: "voice", value: state.preferences.voice });
    if (state.preferences.voice) speak("음성 안내가 켜졌습니다.");
  });
  dom.toggleSeniorModeBtn.addEventListener("click", () => {
    state.preferences.seniorMode = !state.preferences.seniorMode;
    savePreferences();
    applyPreferences();
    recordEvent("toggle_setting", "settings", { setting: "seniorMode", value: state.preferences.seniorMode });
  });
  dom.openStatsBtn.addEventListener("click", openStats);

  [dom.choiceModal, dom.menuModal, dom.paymentModal, dom.helpModal, dom.settingsModal].forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeModal(modal);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      [dom.choiceModal, dom.menuModal, dom.paymentModal, dom.helpModal, dom.settingsModal].forEach((modal) => {
        if (!modal.hidden) closeModal(modal);
      });
    }
  });
}

async function init() {
  bindEvents();
  loadPreferences();
  applyPreferences();
  try {
    await refreshBootstrap();
    await recordEvent("open_app", "home");
  } catch (error) {
    dom.serverStatus.textContent = "서버 연결 실패";
    showToast("Flask 서버로 실행해야 저장 기능을 사용할 수 있습니다.");
    console.error(error);
  }
}

init();
