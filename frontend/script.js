"use strict";

const API_BASE_URL =
    (window.DOUBTBOUNTY_CONFIG && window.DOUBTBOUNTY_CONFIG.API_BASE_URL) ||
    "http://127.0.0.1:8000";

/* ==============================
   APPLICATION STATE
================================= */
const state = {
    currentUser: null,
    campuses: [],
    subjects: [],
    activeView: "dashboard",
    previousView: "dashboard",
    currentDoubtId: null,
    explorePage: 1,
    explorePageSize: 10,
    leaderboardPage: 1,
    leaderboardLimit: 20,
    notifications: [],
};

/* ==============================
   DOM REFERENCES
================================= */
const toastContainer = document.getElementById("toastContainer");

// Auth
const loginSection = document.getElementById("loginSection");
const dashboardSection = document.getElementById("dashboardSection");
const tabLoginBtn = document.getElementById("tabLoginBtn");
const tabRegisterBtn = document.getElementById("tabRegisterBtn");
const loginForm = document.getElementById("loginForm");
const loginBtn = document.getElementById("loginBtn");
const loginMessage = document.getElementById("loginMessage");
const registerForm = document.getElementById("registerForm");
const registerBtn = document.getElementById("registerBtn");
const registerMessage = document.getElementById("registerMessage");
const regCampus = document.getElementById("regCampus");

// Navigation & Header
const sidebar = document.getElementById("sidebar");
const sidebarBackdrop = document.getElementById("sidebarBackdrop");
const menuToggleBtn = document.getElementById("menuToggleBtn");
const sidebarCloseBtn = document.getElementById("sidebarCloseBtn");
const navLinks = document.querySelectorAll(".nav-link[data-view]");
const navModeration = document.getElementById("navModeration");
const navOrgAdmin = document.getElementById("navOrgAdmin");
const exploreHiddenOption = document.getElementById("exploreHiddenOption");
const pageTitle = document.getElementById("pageTitle");
const pageSubtitle = document.getElementById("pageSubtitle");
const headerBountyValue = document.getElementById("headerBountyValue");
const notificationsBtn = document.getElementById("notificationsBtn");
const notifBadge = document.getElementById("notifBadge");
const notificationsDropdown = document.getElementById("notificationsDropdown");
const notificationsList = document.getElementById("notificationsList");
const markAllReadBtn = document.getElementById("markAllReadBtn");
const headerProfileBtn = document.getElementById("headerProfileBtn");
const userAvatar = document.getElementById("userAvatar");
const userName = document.getElementById("userName");
const userCampusLabel = document.getElementById("userCampusLabel");
const logoutBtn = document.getElementById("logoutBtn");

// Dashboard View
const welcomeHeading = document.getElementById("welcomeHeading");
const askDoubtBtn = document.getElementById("askDoubtBtn");
const totalDoubtsEl = document.getElementById("totalDoubts");
const myAnswersEl = document.getElementById("myAnswers");
const bountyBalanceEl = document.getElementById("bountyBalance");
const myPointsEl = document.getElementById("myPoints");
const subjectStatsGrid = document.getElementById("subjectStatsGrid");
const doubtsListEl = document.getElementById("doubtsList");
const viewAllDoubts = document.getElementById("viewAllDoubts");

// Explore View
const exploreSearch = document.getElementById("exploreSearch");
const exploreSearchBtn = document.getElementById("exploreSearchBtn");
const exploreSubject = document.getElementById("exploreSubject");
const exploreCampus = document.getElementById("exploreCampus");
const exploreStatus = document.getElementById("exploreStatus");
const exploreSort = document.getElementById("exploreSort");
const exploreUnanswered = document.getElementById("exploreUnanswered");
const clearFiltersBtn = document.getElementById("clearFiltersBtn");
const exploreResultsCount = document.getElementById("exploreResultsCount");
const exploreAskBtn = document.getElementById("exploreAskBtn");
const exploreDoubtsList = document.getElementById("exploreDoubtsList");
const explorePagination = document.getElementById("explorePagination");

// My Doubts View
const myDoubtsStatusFilter = document.getElementById("myDoubtsStatusFilter");
const myDoubtsAskBtn = document.getElementById("myDoubtsAskBtn");
const myDoubtsList = document.getElementById("myDoubtsList");

// Doubt Detail View
const backFromDetailBtn = document.getElementById("backFromDetailBtn");
const doubtDetailContainer = document.getElementById("doubtDetailContainer");
const answersHeading = document.getElementById("answersHeading");
const answersList = document.getElementById("answersList");
const submitAnswerForm = document.getElementById("submitAnswerForm");
const answerBodyInput = document.getElementById("answerBodyInput");
const answerCharCounter = document.getElementById("answerCharCounter");
const submitAnswerBtn = document.getElementById("submitAnswerBtn");
const answerFormMessage = document.getElementById("answerFormMessage");

// Leaderboard View
const leaderboardWeekLabel = document.getElementById("leaderboardWeekLabel");
const leaderboardWeek = document.getElementById("leaderboardWeek");
const leaderboardCampus = document.getElementById("leaderboardCampus");
const leaderboardSubject = document.getElementById("leaderboardSubject");
const leaderboardApplyBtn = document.getElementById("leaderboardApplyBtn");
const leaderboardResetBtn = document.getElementById("leaderboardResetBtn");
const leaderboardBody = document.getElementById("leaderboardBody");
const leaderboardPagination = document.getElementById("leaderboardPagination");

// Profile View
const profileBackBar = document.getElementById("profileBackBar");
const backToMyProfileBtn = document.getElementById("backToMyProfileBtn");
const profileHero = document.getElementById("profileHero");
const profileTopSubjects = document.getElementById("profileTopSubjects");
const profileRecentSolved = document.getElementById("profileRecentSolved");

// Ask Doubt Modal
const askDoubtModal = document.getElementById("askDoubtModal");
const closeAskModalBtn = document.getElementById("closeAskModalBtn");
const cancelAskModalBtn = document.getElementById("cancelAskModalBtn");
const askDoubtForm = document.getElementById("askDoubtForm");
const doubtSubject = document.getElementById("doubtSubject");
const doubtBounty = document.getElementById("doubtBounty");
const modalBountyHint = document.getElementById("modalBountyHint");
const doubtTitle = document.getElementById("doubtTitle");
const doubtDescription = document.getElementById("doubtDescription");
const doubtWhatTried = document.getElementById("doubtWhatTried");
const titleCharCounter = document.getElementById("titleCharCounter");
const descCharCounter = document.getElementById("descCharCounter");
const triedCharCounter = document.getElementById("triedCharCounter");
const askDoubtError = document.getElementById("askDoubtError");
const submitDoubtBtn = document.getElementById("submitDoubtBtn");

// Report Modal
const reportModal = document.getElementById("reportModal");
const closeReportModalBtn = document.getElementById("closeReportModalBtn");
const cancelReportModalBtn = document.getElementById("cancelReportModalBtn");
const reportForm = document.getElementById("reportForm");
const reportTargetLabel = document.getElementById("reportTargetLabel");
const reportReasonInput = document.getElementById("reportReasonInput");
const reportError = document.getElementById("reportError");
const submitReportBtn = document.getElementById("submitReportBtn");
let reportTarget = { type: null, id: null };

// Weekly Digest View
const digestWeekInput = document.getElementById("digestWeekInput");
const digestCampusSelect = document.getElementById("digestCampusSelect");
const loadDigestBtn = document.getElementById("loadDigestBtn");
const generateDigestBtn = document.getElementById("generateDigestBtn");
const digestContent = document.getElementById("digestContent");

// Moderation View
const moderationScopeHint = document.getElementById("moderationScopeHint");
const refreshModerationBtn = document.getElementById("refreshModerationBtn");
const moderationReportsList = document.getElementById("moderationReportsList");
const flagsWeekInput = document.getElementById("flagsWeekInput");
const loadFlagsBtn = document.getElementById("loadFlagsBtn");
const moderationFlagsList = document.getElementById("moderationFlagsList");

// Org Admin View
const createCampusForm = document.getElementById("createCampusForm");
const newCampusName = document.getElementById("newCampusName");
const newCampusLocation = document.getElementById("newCampusLocation");
const createCampusBtn = document.getElementById("createCampusBtn");
const createCampusMsg = document.getElementById("createCampusMsg");
const createSubjectForm = document.getElementById("createSubjectForm");
const newSubjectName = document.getElementById("newSubjectName");
const newSubjectSlug = document.getElementById("newSubjectSlug");
const createSubjectBtn = document.getElementById("createSubjectBtn");
const createSubjectMsg = document.getElementById("createSubjectMsg");
const reactivateSubjectForm = document.getElementById("reactivateSubjectForm");
const reactivateSubjectId = document.getElementById("reactivateSubjectId");
const adminSubjectsList = document.getElementById("adminSubjectsList");

/* ==============================
   SAFE DOM & FORMATTING HELPERS
================================= */
function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, val] of Object.entries(attrs)) {
        if (val === undefined || val === null) continue;
        if (key === "className") {
            node.className = val;
        } else if (key === "text") {
            node.textContent = String(val);
        } else if (key.startsWith("on") && typeof val === "function") {
            node.addEventListener(key.slice(2).toLowerCase(), val);
        } else if (key === "dataset" && typeof val === "object") {
            for (const [dKey, dVal] of Object.entries(val)) {
                node.dataset[dKey] = String(dVal);
            }
        } else {
            node.setAttribute(key, String(val));
        }
    }
    const list = Array.isArray(children) ? children : [children];
    for (const child of list) {
        if (child === null || child === undefined) continue;
        if (typeof child === "string" || typeof child === "number") {
            node.appendChild(document.createTextNode(String(child)));
        } else {
            node.appendChild(child);
        }
    }
    return node;
}

function clearElement(node) {
    while (node.firstChild) {
        node.removeChild(node.firstChild);
    }
}

function showToast(message, type = "info") {
    const toast = el("div", { className: `toast ${type}`, text: message });
    toastContainer.appendChild(toast);
    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 3500);
}

function formatDateTime(value) {
    if (!value) return "—";
    const normalized = String(value).replace(" ", "T");
    const date = new Date(normalized);
    if (Number.isNaN(date.getTime())) {
        return String(value);
    }
    return date.toLocaleString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });
}

function getInitials(name) {
    if (!name) return "U";
    return name
        .trim()
        .split(/\s+/)
        .slice(0, 2)
        .map((part) => part[0].toUpperCase())
        .join("");
}

function statusBadgeClass(status) {
    switch (status) {
        case "open":
            return "badge badge-open";
        case "solved":
            return "badge badge-solved";
        case "expired":
            return "badge badge-expired";
        case "hidden":
            return "badge badge-hidden";
        default:
            return "badge badge-withdrawn";
    }
}

function formatRole(role) {
    if (!role) return "Member";
    return role.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function extractApiError(data, fallbackMessage) {
    if (!data) return fallbackMessage;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
        return data.detail.map((err) => err.msg || JSON.stringify(err)).join("; ");
    }
    if (typeof data.message === "string") return data.message;
    return fallbackMessage;
}

/* ==============================
   API CLIENT (WITH 401 HANDLING)
================================= */
async function apiFetch(path, options = {}) {
    const { method = "GET", body = null, auth = true } = options;
    const headers = {};
    if (body !== null) {
        headers["Content-Type"] = "application/json";
    }

    const token = localStorage.getItem("access_token");
    if (auth) {
        if (!token) {
            handleUnauthorized("Please log in to continue.");
            throw new Error("Authentication required");
        }
        headers["Authorization"] = `Bearer ${token}`;
    }

    let response;
    try {
        response = await fetch(`${API_BASE_URL}${path}`, {
            method,
            headers,
            body: body !== null ? JSON.stringify(body) : undefined,
        });
    } catch (_networkError) {
        throw new Error("Unable to reach the backend server. Ensure FastAPI is running on http://127.0.0.1:8000.");
    }

    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
        data = await response.json();
    }

    if (response.status === 401 && auth) {
        handleUnauthorized("Your session has expired. Please log in again.");
        throw new Error(extractApiError(data, "Unauthorized"));
    }

    if (!response.ok) {
        throw new Error(extractApiError(data, `Request failed (${response.status})`));
    }

    return data;
}

function handleUnauthorized(message) {
    localStorage.removeItem("access_token");
    state.currentUser = null;
    dashboardSection.hidden = true;
    loginSection.hidden = false;
    closeAskModal();
    notificationsDropdown.hidden = true;
    if (message) {
        loginMessage.style.color = "#d63031";
        loginMessage.textContent = message;
        showToast(message, "warning");
    }
}

/* ==============================
   INITIALIZATION & AUTH
================================= */
async function loadCampusesForSelects() {
    try {
        const campuses = await apiFetch("/campuses", { auth: false });
        state.campuses = Array.isArray(campuses) ? campuses : [];
        populateCampusSelect(regCampus, "Select your campus...");
        populateCampusSelect(exploreCampus, "All Campuses");
        populateCampusSelect(leaderboardCampus, "All Campuses");
        populateCampusSelect(digestCampusSelect, "Organisation-wide");
    } catch (error) {
        showToast(error.message, "error");
    }
}

function populateCampusSelect(selectEl, defaultLabel) {
    const currentValue = selectEl.value;
    clearElement(selectEl);
    selectEl.appendChild(el("option", { value: "", text: defaultLabel }));
    for (const c of state.campuses) {
        const label = c.location ? `${c.name} (${c.location})` : c.name;
        selectEl.appendChild(el("option", { value: c.id, text: label }));
    }
    if (currentValue) selectEl.value = currentValue;
}

async function loadSubjectsForSelects() {
    try {
        const subjects = await apiFetch("/subjects");
        state.subjects = Array.isArray(subjects) ? subjects : [];
        populateSubjectSelect(exploreSubject, "All Subjects");
        populateSubjectSelect(leaderboardSubject, "All Subjects");
        populateSubjectSelect(doubtSubject, "Select subject...");
    } catch (error) {
        showToast(error.message, "error");
    }
}

function populateSubjectSelect(selectEl, defaultLabel) {
    const currentValue = selectEl.value;
    clearElement(selectEl);
    selectEl.appendChild(el("option", { value: "", text: defaultLabel }));
    for (const s of state.subjects) {
        selectEl.appendChild(el("option", { value: s.id, text: s.name }));
    }
    if (currentValue) selectEl.value = currentValue;
}

function switchAuthTab(mode) {
    const isLogin = mode === "login";
    tabLoginBtn.classList.toggle("active", isLogin);
    tabRegisterBtn.classList.toggle("active", !isLogin);
    tabLoginBtn.setAttribute("aria-selected", String(isLogin));
    tabRegisterBtn.setAttribute("aria-selected", String(!isLogin));
    loginForm.hidden = !isLogin;
    registerForm.hidden = isLogin;
    loginMessage.textContent = "";
    registerMessage.textContent = "";
}

tabLoginBtn.addEventListener("click", () => switchAuthTab("login"));
tabRegisterBtn.addEventListener("click", () => switchAuthTab("register"));

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    loginBtn.disabled = true;
    loginBtn.textContent = "Logging in...";
    loginMessage.textContent = "";

    try {
        const data = await apiFetch("/auth/login", {
            method: "POST",
            auth: false,
            body: { email, password },
        });
        localStorage.setItem("access_token", data.access_token);
        loginForm.reset();
        await enterAuthenticatedApp();
    } catch (error) {
        loginMessage.style.color = "#d63031";
        loginMessage.textContent = error.message;
    } finally {
        loginBtn.disabled = false;
        loginBtn.textContent = "Login";
    }
});

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = document.getElementById("regName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const password = document.getElementById("regPassword").value;
    const campusId = Number(regCampus.value);

    if (!campusId) {
        registerMessage.style.color = "#d63031";
        registerMessage.textContent = "Please select your campus.";
        return;
    }

    registerBtn.disabled = true;
    registerBtn.textContent = "Creating account...";
    registerMessage.textContent = "";

    try {
        await apiFetch("/auth/register", {
            method: "POST",
            auth: false,
            body: { name, email, password, campus_id: campusId },
        });
        registerForm.reset();
        switchAuthTab("login");
        document.getElementById("email").value = email;
        loginMessage.style.color = "#16a34a";
        loginMessage.textContent = "Account created! Please log in.";
        showToast("Registration successful. You can now log in.", "success");
    } catch (error) {
        registerMessage.style.color = "#d63031";
        registerMessage.textContent = error.message;
    } finally {
        registerBtn.disabled = false;
        registerBtn.textContent = "Create Account";
    }
});

logoutBtn.addEventListener("click", () => {
    localStorage.removeItem("access_token");
    state.currentUser = null;
    dashboardSection.hidden = true;
    loginSection.hidden = false;
    loginForm.reset();
    loginMessage.textContent = "";
    notificationsDropdown.hidden = true;
    showToast("Logged out successfully.", "info");
});

async function refreshCurrentUser() {
    const me = await apiFetch("/me");
    state.currentUser = me;
    userAvatar.textContent = getInitials(me.name);
    userName.textContent = me.name;
    userCampusLabel.textContent = `${me.campus} • ${formatRole(me.role)}`;
    headerBountyValue.textContent = `${me.current_weekly_bounty_left} pts`;
    welcomeHeading.textContent = `Welcome back, ${me.name.split(" ")[0]}!`;
    modalBountyHint.textContent = `Weekly remaining: ${me.current_weekly_bounty_left} pts`;

    const isModerator = me.role === "campus_admin" || me.role === "org_admin";
    const isOrgAdmin = me.role === "org_admin";
    navModeration.hidden = !isModerator;
    navOrgAdmin.hidden = !isOrgAdmin;
    exploreHiddenOption.hidden = !isModerator;
    generateDigestBtn.hidden = !isOrgAdmin;
    if (isModerator) {
        moderationScopeHint.textContent = isOrgAdmin
            ? "Organisation-wide moderation scope: review all open reports."
            : `Campus-scoped moderation (${me.campus}): review reports for your campus.`;
    }
    return me;
}

async function enterAuthenticatedApp() {
    await refreshCurrentUser();
    loginSection.hidden = true;
    dashboardSection.hidden = false;
    await Promise.all([
        loadCampusesForSelects(),
        loadSubjectsForSelects(),
        loadNotifications(),
    ]);
    await navigateTo("dashboard");
}

/* ==============================
   NAVIGATION & RESPONSIVE DRAWER
================================= */
const VIEW_META = {
    dashboard: { title: "Dashboard", subtitle: "Overview of your learning activity and campus doubts." },
    explore: { title: "Explore Doubts", subtitle: "Search, filter, and help peers across campuses." },
    "my-doubts": { title: "My Doubts", subtitle: "Track questions you have asked and manage open bounties." },
    "doubt-detail": { title: "Doubt Details", subtitle: "Review the problem, solutions, and bounty status." },
    leaderboard: { title: "Leaderboard", subtitle: "Weekly top contributors ranked by impact." },
    profile: { title: "User Profile", subtitle: "Contribution stats, top subjects, and solved doubts." },
    digest: { title: "Weekly Digest", subtitle: "Weekly summary of doubts, resolution times, and top contributors." },
    moderation: { title: "Moderation", subtitle: "Review abuse reports and weekly collusion flags." },
    "org-admin": { title: "Org Admin", subtitle: "Manage campuses and global study subjects." },
};

function openMobileSidebar() {
    sidebar.classList.add("open");
    sidebarBackdrop.hidden = false;
}

function closeMobileSidebar() {
    sidebar.classList.remove("open");
    sidebarBackdrop.hidden = true;
}

menuToggleBtn.addEventListener("click", openMobileSidebar);
sidebarCloseBtn.addEventListener("click", closeMobileSidebar);
sidebarBackdrop.addEventListener("click", closeMobileSidebar);

async function navigateTo(view, params = {}) {
    closeMobileSidebar();
    notificationsDropdown.hidden = true;

    if (view !== "doubt-detail" && state.activeView !== "doubt-detail") {
        state.previousView = state.activeView;
    } else if (view === "doubt-detail" && state.activeView !== "doubt-detail") {
        state.previousView = state.activeView;
    }

    state.activeView = view;

    document.querySelectorAll(".view-section").forEach((sec) => {
        sec.hidden = sec.id !== `view-${view}`;
    });

    navLinks.forEach((link) => {
        const target = link.dataset.view;
        const isActive = target === view || (view === "doubt-detail" && target === state.previousView);
        link.classList.toggle("active", isActive);
    });

    const meta = VIEW_META[view] || VIEW_META.dashboard;
    pageTitle.textContent = meta.title;
    pageSubtitle.textContent = meta.subtitle;

    if (view === "dashboard") {
        await loadDashboardView();
    } else if (view === "explore") {
        await loadExploreView();
    } else if (view === "my-doubts") {
        await loadMyDoubtsView();
    } else if (view === "doubt-detail" && params.doubtId) {
        state.currentDoubtId = params.doubtId;
        await loadDoubtDetailView(params.doubtId);
    } else if (view === "leaderboard") {
        await loadLeaderboardView();
    } else if (view === "profile") {
        const targetUserId = params.userId || state.currentUser.id;
        await loadProfileView(targetUserId);
    } else if (view === "digest") {
        await loadDigestView();
    } else if (view === "moderation") {
        await loadModerationView();
    } else if (view === "org-admin") {
        await loadOrgAdminView();
    }
}

navLinks.forEach((link) => {
    link.addEventListener("click", (event) => {
        event.preventDefault();
        const view = link.dataset.view;
        if (view === "explore") state.explorePage = 1;
        if (view === "leaderboard") state.leaderboardPage = 1;
        navigateTo(view);
    });
});

headerProfileBtn.addEventListener("click", () => {
    navigateTo("profile", { userId: state.currentUser.id });
});

viewAllDoubts.addEventListener("click", (event) => {
    event.preventDefault();
    state.explorePage = 1;
    navigateTo("explore");
});

/* ==============================
   NOTIFICATIONS
================================= */
async function loadNotifications() {
    try {
        const items = await apiFetch("/notifications");
        state.notifications = Array.isArray(items) ? items : [];
        renderNotifications();
    } catch (_error) {
        // Non-blocking for main app flow
    }
}

function renderNotifications() {
    const count = state.notifications.length;
    notifBadge.textContent = String(count);
    notifBadge.hidden = count === 0;

    clearElement(notificationsList);
    if (count === 0) {
        notificationsList.appendChild(el("p", { className: "empty-state-sm", text: "No unread notifications." }));
        return;
    }

    const kindLabels = {
        answer_posted: "New answer posted on your doubt",
        answer_accepted: "Your answer was accepted!",
        answer_verified: "Your answer was mentor-verified!",
    };

    for (const n of state.notifications) {
        const item = el(
            "button",
            {
                type: "button",
                className: "notification-item",
                onClick: async () => {
                    await markNotificationsRead([n.id]);
                    notificationsDropdown.hidden = true;
                    navigateTo("doubt-detail", { doubtId: n.doubt_id });
                },
            },
            [
                el("strong", { text: kindLabels[n.kind] || n.kind }),
                el("small", { text: `Doubt #${n.doubt_id} • ${formatDateTime(n.created_at)}` }),
            ]
        );
        notificationsList.appendChild(item);
    }
}

async function markNotificationsRead(ids) {
    if (!ids.length) return;
    try {
        await apiFetch("/notifications/read", {
            method: "POST",
            body: { notification_ids: ids },
        });
        await loadNotifications();
    } catch (error) {
        showToast(error.message, "error");
    }
}

notificationsBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    notificationsDropdown.hidden = !notificationsDropdown.hidden;
});

markAllReadBtn.addEventListener("click", () => {
    const ids = state.notifications.map((n) => n.id);
    markNotificationsRead(ids);
});

document.addEventListener("click", (event) => {
    if (!notificationsDropdown.hidden && !event.target.closest(".notifications-wrapper")) {
        notificationsDropdown.hidden = true;
    }
});

/* ==============================
   DOUBT CARD RENDERER (SAFE DOM)
================================= */
function createDoubtCard(doubt) {
    const askerBtn = el("button", {
        type: "button",
        className: "meta-author-btn",
        text: doubt.asker_name,
        onClick: (e) => {
            e.stopPropagation();
            navigateTo("profile", { userId: doubt.asker_id });
        },
    });

    const card = el(
        "article",
        {
            className: "doubt-card",
            tabindex: "0",
            onClick: () => navigateTo("doubt-detail", { doubtId: doubt.id }),
            onKeydown: (e) => {
                if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    navigateTo("doubt-detail", { doubtId: doubt.id });
                }
            },
        },
        [
            el("div", { className: "doubt-card-top" }, [
                el("h3", { className: "doubt-card-title", text: doubt.title }),
                el("div", { className: "doubt-badges" }, [
                    el("span", { className: "badge badge-subject", text: doubt.subject_name }),
                    el("span", { className: "badge badge-bounty", text: `${doubt.bounty_points} pts` }),
                    el("span", { className: statusBadgeClass(doubt.status), text: doubt.status }),
                ]),
            ]),
            el("div", { className: "doubt-card-meta" }, [
                el("span", {}, ["Asked by ", askerBtn]),
                el("span", { text: `Campus: ${doubt.campus_name}` }),
                el("span", { text: `${doubt.answer_count} ${doubt.answer_count === 1 ? "answer" : "answers"}` }),
                el("span", { text: formatDateTime(doubt.created_at) }),
            ]),
        ]
    );
    return card;
}

/* ==============================
   VIEW: DASHBOARD
================================= */
async function loadDashboardView() {
    clearElement(subjectStatsGrid);
    subjectStatsGrid.appendChild(el("p", { className: "loading-message", text: "Loading subject statistics..." }));
    clearElement(doubtsListEl);
    doubtsListEl.appendChild(el("p", { className: "loading-message", text: "Loading recent doubts..." }));

    try {
        const [me, profile, recentDoubts, subjectStats] = await Promise.all([
            refreshCurrentUser(),
            apiFetch(`/users/${state.currentUser.id}/profile`),
            apiFetch("/doubts?sort=newest&page=1&page_size=5"),
            apiFetch("/stats/subjects"),
        ]);

        totalDoubtsEl.textContent = String(recentDoubts.total ?? 0);
        myAnswersEl.textContent = String(profile.accepted_answers_count ?? 0);
        bountyBalanceEl.textContent = `${me.current_weekly_bounty_left} pts`;
        myPointsEl.textContent = `${me.total_earned_points} pts`;

        clearElement(subjectStatsGrid);
        if (!Array.isArray(subjectStats) || subjectStats.length === 0) {
            subjectStatsGrid.appendChild(el("p", { className: "empty-state", text: "No active subjects found." }));
        } else {
            for (const stat of subjectStats) {
                const medianText = stat.median_resolution_hours !== null
                    ? `${stat.median_resolution_hours}h`
                    : "—";
                const card = el(
                    "div",
                    {
                        className: "subject-stat-card",
                        onClick: () => {
                            exploreSubject.value = String(stat.subject_id);
                            state.explorePage = 1;
                            navigateTo("explore");
                        },
                    },
                    [
                        el("h3", { text: stat.name }),
                        el("div", { className: "subject-stat-metrics" }, [
                            el("span", {}, ["Open: ", el("strong", { text: stat.open_count })]),
                            el("span", {}, ["Solved: ", el("strong", { text: stat.solved_count })]),
                            el("span", {}, ["Unanswered: ", el("strong", { text: stat.unanswered_backlog })]),
                            el("span", {}, ["Median: ", el("strong", { text: medianText })]),
                        ]),
                    ]
                );
                subjectStatsGrid.appendChild(card);
            }
        }

        clearElement(doubtsListEl);
        if (!recentDoubts.items || recentDoubts.items.length === 0) {
            doubtsListEl.appendChild(el("p", { className: "empty-state", text: "No doubts posted yet. Ask the first one!" }));
        } else {
            for (const doubt of recentDoubts.items) {
                doubtsListEl.appendChild(createDoubtCard(doubt));
            }
        }
    } catch (error) {
        clearElement(doubtsListEl);
        doubtsListEl.appendChild(el("p", { className: "empty-state", text: error.message }));
        showToast(error.message, "error");
    }
}

/* ==============================
   VIEW: EXPLORE DOUBTS
================================= */
async function loadExploreView() {
    clearElement(exploreDoubtsList);
    exploreDoubtsList.appendChild(el("p", { className: "loading-message", text: "Loading doubts..." }));

    const params = new URLSearchParams();
    if (exploreSearch.value.trim()) params.set("q", exploreSearch.value.trim());
    if (exploreSubject.value) params.set("subject_id", exploreSubject.value);
    if (exploreCampus.value) params.set("campus_id", exploreCampus.value);
    if (exploreStatus.value) params.set("status", exploreStatus.value);
    if (exploreUnanswered.checked) params.set("unanswered_only", "true");
    params.set("sort", exploreSort.value || "newest");
    params.set("page", String(state.explorePage));
    params.set("page_size", String(state.explorePageSize));

    try {
        const data = await apiFetch(`/doubts?${params.toString()}`);
        const total = data.total ?? 0;
        exploreResultsCount.textContent = `${total} ${total === 1 ? "doubt" : "doubts"} found`;

        clearElement(exploreDoubtsList);
        if (!data.items || data.items.length === 0) {
            exploreDoubtsList.appendChild(el("p", { className: "empty-state", text: "No doubts match your filters." }));
        } else {
            for (const doubt of data.items) {
                exploreDoubtsList.appendChild(createDoubtCard(doubt));
            }
        }

        renderPagination(
            explorePagination,
            state.explorePage,
            state.explorePageSize,
            total,
            (newPage) => {
                state.explorePage = newPage;
                loadExploreView();
            }
        );
    } catch (error) {
        clearElement(exploreDoubtsList);
        exploreDoubtsList.appendChild(el("p", { className: "empty-state", text: error.message }));
        showToast(error.message, "error");
    }
}

function renderPagination(container, page, pageSize, total, onPageChange) {
    clearElement(container);
    const totalPages = Math.max(1, Math.ceil(total / pageSize));
    if (totalPages <= 1) return;

    const prevBtn = el("button", {
        type: "button",
        className: "secondary-button btn-sm",
        text: "Previous",
        disabled: page <= 1 ? "disabled" : null,
        onClick: () => onPageChange(page - 1),
    });
    const info = el("span", { text: `Page ${page} of ${totalPages}` });
    const nextBtn = el("button", {
        type: "button",
        className: "secondary-button btn-sm",
        text: "Next",
        disabled: page >= totalPages ? "disabled" : null,
        onClick: () => onPageChange(page + 1),
    });

    container.appendChild(prevBtn);
    container.appendChild(info);
    container.appendChild(nextBtn);
}

exploreSearchBtn.addEventListener("click", () => {
    state.explorePage = 1;
    loadExploreView();
});

exploreSearch.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        state.explorePage = 1;
        loadExploreView();
    }
});

[exploreSubject, exploreCampus, exploreStatus, exploreSort, exploreUnanswered].forEach((control) => {
    control.addEventListener("change", () => {
        state.explorePage = 1;
        loadExploreView();
    });
});

clearFiltersBtn.addEventListener("click", () => {
    exploreSearch.value = "";
    exploreSubject.value = "";
    exploreCampus.value = "";
    exploreStatus.value = "";
    exploreSort.value = "newest";
    exploreUnanswered.checked = false;
    state.explorePage = 1;
    loadExploreView();
});

/* ==============================
   VIEW: MY DOUBTS
================================= */
async function loadMyDoubtsView() {
    clearElement(myDoubtsList);
    myDoubtsList.appendChild(el("p", { className: "loading-message", text: "Loading your doubts..." }));

    try {
        const statusVal = myDoubtsStatusFilter.value;
        const baseParams = new URLSearchParams({ sort: "newest", page_size: "100" });
        if (statusVal) baseParams.set("status", statusVal);

        let allItems = [];
        let page = 1;
        let total = 0;

        do {
            baseParams.set("page", String(page));
            const res = await apiFetch(`/doubts?${baseParams.toString()}`);
            total = res.total ?? 0;
            if (Array.isArray(res.items)) {
                allItems = allItems.concat(res.items);
            }
            page += 1;
        } while (allItems.length < total && page <= 10);

        const mine = allItems.filter((d) => d.asker_id === state.currentUser.id);

        clearElement(myDoubtsList);
        if (mine.length === 0) {
            myDoubtsList.appendChild(el("p", { className: "empty-state", text: "You haven't posted any doubts matching this filter yet." }));
            return;
        }

        for (const doubt of mine) {
            myDoubtsList.appendChild(createDoubtCard(doubt));
        }
    } catch (error) {
        clearElement(myDoubtsList);
        myDoubtsList.appendChild(el("p", { className: "empty-state", text: error.message }));
        showToast(error.message, "error");
    }
}

myDoubtsStatusFilter.addEventListener("change", loadMyDoubtsView);

/* ==============================
   VIEW: DOUBT DETAIL & ANSWERS
================================= */
backFromDetailBtn.addEventListener("click", () => {
    const target = state.previousView && state.previousView !== "doubt-detail"
        ? state.previousView
        : "explore";
    navigateTo(target);
});

async function loadDoubtDetailView(doubtId) {
    clearElement(doubtDetailContainer);
    doubtDetailContainer.appendChild(el("p", { className: "loading-message", text: "Loading doubt details..." }));
    clearElement(answersList);
    submitAnswerForm.hidden = true;
    answerFormMessage.textContent = "";

    try {
        const doubt = await apiFetch(`/doubts/${doubtId}`);
        renderDoubtDetail(doubt);
        renderAnswersList(doubt);
        configureAnswerForm(doubt);
    } catch (error) {
        clearElement(doubtDetailContainer);
        doubtDetailContainer.appendChild(el("p", { className: "empty-state", text: error.message }));
        showToast(error.message, "error");
    }
}

function canWithdrawDoubt(doubt) {
    if (!state.currentUser || doubt.asker_id !== state.currentUser.id) return false;
    if (doubt.status !== "open") return false;
    if ((doubt.answers || []).some((a) => !a.is_hidden)) return false;
    const createdAt = new Date(String(doubt.created_at).replace(" ", "T"));
    if (Number.isNaN(createdAt.getTime())) return false;
    const diffMinutes = (Date.now() - createdAt.getTime()) / 60000;
    return diffMinutes <= 15;
}

function renderDoubtDetail(doubt) {
    clearElement(doubtDetailContainer);

    const askerBtn = el("button", {
        type: "button",
        className: "meta-author-btn",
        text: doubt.asker_name,
        onClick: () => navigateTo("profile", { userId: doubt.asker_id }),
    });

    const header = el("div", { className: "doubt-detail-header" }, [
        el("div", {}, [
            el("h1", { text: doubt.title }),
            el("div", { className: "doubt-card-meta", style: "margin-top: 8px;" }, [
                el("span", {}, ["Asked by ", askerBtn]),
                el("span", { text: `Campus: ${doubt.campus_name}` }),
                el("span", { text: `Created: ${formatDateTime(doubt.created_at)}` }),
                doubt.solved_at ? el("span", { text: `Solved: ${formatDateTime(doubt.solved_at)}` }) : null,
            ]),
        ]),
        el("div", { className: "doubt-badges" }, [
            el("span", { className: "badge badge-subject", text: doubt.subject_name }),
            el("span", { className: "badge badge-bounty", text: `${doubt.bounty_points} pts bounty` }),
            el("span", { className: statusBadgeClass(doubt.status), text: doubt.status }),
        ]),
    ]);

    const body = el("div", { className: "doubt-detail-body" }, [
        el("div", { className: "detail-block" }, [
            el("h3", { text: "Problem Description" }),
            el("p", { text: doubt.description }),
        ]),
        el("div", { className: "detail-block" }, [
            el("h3", { text: "What I Tried" }),
            el("p", { text: doubt.what_i_tried }),
        ]),
    ]);

    doubtDetailContainer.appendChild(header);
    doubtDetailContainer.appendChild(body);

    const detailActions = el("div", { className: "detail-actions" });

    if (canWithdrawDoubt(doubt)) {
        const withdrawBtn = el("button", {
            type: "button",
            className: "danger-button btn-sm",
            text: "Withdraw Doubt & Refund Bounty",
            onClick: async () => {
                if (!window.confirm("Withdraw this doubt and refund its bounty to your weekly wallet?")) return;
                withdrawBtn.disabled = true;
                try {
                    const res = await apiFetch(`/doubts/${doubt.id}`, { method: "DELETE" });
                    showToast(res.message || "Doubt withdrawn.", "success");
                    await refreshCurrentUser();
                    await loadDoubtDetailView(doubt.id);
                } catch (error) {
                    showToast(error.message, "error");
                    withdrawBtn.disabled = false;
                }
            },
        });
        detailActions.appendChild(withdrawBtn);
    }

    if (doubt.status !== "hidden") {
        const reportDoubtBtn = el("button", {
            type: "button",
            className: "secondary-button btn-sm",
            text: "Report Doubt",
            onClick: () => openReportModal("doubt", doubt.id),
        });
        detailActions.appendChild(reportDoubtBtn);
    }

    if (detailActions.childNodes.length > 0) {
        doubtDetailContainer.appendChild(detailActions);
    }
}

function renderAnswersList(doubt) {
    const answers = doubt.answers || [];
    answersHeading.textContent = `Answers (${answers.length})`;
    clearElement(answersList);

    if (answers.length === 0) {
        answersList.appendChild(el("p", { className: "empty-state", text: "No answers yet. Be the first to help!" }));
        return;
    }

    const isAsker = state.currentUser && doubt.asker_id === state.currentUser.id;
    const isAdmin = state.currentUser && (state.currentUser.role === "campus_admin" || state.currentUser.role === "org_admin");

    for (const ans of answers) {
        const isAuthor = state.currentUser && ans.author_id === state.currentUser.id;

        const authorBtn = el("button", {
            type: "button",
            className: "meta-author-btn",
            text: ans.author_name,
            onClick: () => navigateTo("profile", { userId: ans.author_id }),
        });

        const badges = el("div", { className: "doubt-badges" });
        if (ans.is_accepted) {
            badges.appendChild(el("span", { className: "badge badge-solved", text: "Accepted Answer" }));
        }
        if (ans.mentor_verified) {
            badges.appendChild(el("span", { className: "badge badge-verified", text: "Mentor Verified" }));
        }
        if (ans.is_hidden) {
            badges.appendChild(el("span", { className: "badge badge-hidden", text: "Hidden" }));
        }

        const bodyEl = el("p", { className: "answer-body", text: ans.body });

        const upvoteBtn = el("button", {
            type: "button",
            className: "upvote-btn",
            text: `▲ Upvote (${ans.upvotes ?? 0})`,
            disabled: isAuthor || doubt.status === "hidden" || ans.is_hidden ? "disabled" : null,
            onClick: async () => {
                upvoteBtn.disabled = true;
                try {
                    const res = await apiFetch(`/answers/${ans.id}/upvote`, { method: "POST" });
                    upvoteBtn.classList.toggle("upvoted", Boolean(res.upvoted));
                    upvoteBtn.textContent = `▲ Upvote (${res.upvotes})`;
                } catch (error) {
                    showToast(error.message, "error");
                } finally {
                    upvoteBtn.disabled = false;
                }
            },
        });

        const actions = el("div", { className: "answer-actions" }, [upvoteBtn]);

        if (isAsker && doubt.status === "open" && !ans.is_hidden) {
            const acceptBtn = el("button", {
                type: "button",
                className: "primary-button btn-sm",
                text: "Accept Answer",
                onClick: async () => {
                    if (!window.confirm("Accept this answer? This will mark the doubt solved and transfer the bounty.")) return;
                    acceptBtn.disabled = true;
                    try {
                        const res = await apiFetch(`/doubts/${doubt.id}/accept/${ans.id}`, { method: "POST" });
                        showToast(res.message || "Answer accepted!", "success");
                        await refreshCurrentUser();
                        await loadDoubtDetailView(doubt.id);
                    } catch (error) {
                        showToast(error.message, "error");
                        acceptBtn.disabled = false;
                    }
                },
            });
            actions.appendChild(acceptBtn);
        }

        let editContainer = null;
        if (isAuthor && doubt.status === "open" && !ans.is_accepted && !ans.mentor_verified && !ans.is_hidden) {
            const editBtn = el("button", {
                type: "button",
                className: "secondary-button btn-sm",
                text: "Edit",
                onClick: () => {
                    if (editContainer) {
                        editContainer.hidden = !editContainer.hidden;
                    }
                },
            });
            actions.appendChild(editBtn);

            const editTextarea = el("textarea", { rows: "4", minlength: "20", maxlength: "4000" });
            editTextarea.value = ans.body;
            const saveEditBtn = el("button", {
                type: "button",
                className: "primary-button btn-sm",
                text: "Save Changes",
                onClick: async () => {
                    const updatedBody = editTextarea.value.trim();
                    if (updatedBody.length < 20) {
                        showToast("Answer must be at least 20 characters.", "error");
                        return;
                    }
                    saveEditBtn.disabled = true;
                    try {
                        await apiFetch(`/answers/${ans.id}`, {
                            method: "PATCH",
                            body: { body: updatedBody },
                        });
                        showToast("Answer updated.", "success");
                        await loadDoubtDetailView(doubt.id);
                    } catch (error) {
                        showToast(error.message, "error");
                        saveEditBtn.disabled = false;
                    }
                },
            });
            const cancelEditBtn = el("button", {
                type: "button",
                className: "secondary-button btn-sm",
                text: "Cancel",
                onClick: () => {
                    editContainer.hidden = true;
                },
            });
            editContainer = el("div", { className: "answer-edit-form", hidden: "hidden" }, [
                editTextarea,
                el("div", { className: "answer-actions" }, [saveEditBtn, cancelEditBtn]),
            ]);
        }

        if (isAdmin && !ans.mentor_verified && !ans.is_hidden && doubt.status !== "hidden") {
            const verifyBtn = el("button", {
                type: "button",
                className: "secondary-button btn-sm",
                text: "Mentor Verify",
                onClick: async () => {
                    verifyBtn.disabled = true;
                    try {
                        await apiFetch(`/answers/${ans.id}/verify`, { method: "POST" });
                        showToast("Answer mentor-verified!", "success");
                        await loadDoubtDetailView(doubt.id);
                    } catch (error) {
                        showToast(error.message, "error");
                        verifyBtn.disabled = false;
                    }
                },
            });
            actions.appendChild(verifyBtn);
        }

        if (!ans.is_hidden && doubt.status !== "hidden") {
            const reportAnsBtn = el("button", {
                type: "button",
                className: "secondary-button btn-sm",
                text: "Report",
                onClick: () => openReportModal("answer", ans.id),
            });
            actions.appendChild(reportAnsBtn);
        }

        const card = el(
            "article",
            { className: `answer-card${ans.is_accepted ? " accepted" : ""}` },
            [
                el("div", { className: "answer-card-header" }, [
                    el("div", { className: "answer-author-info" }, [
                        authorBtn,
                        el("span", { text: `Posted ${formatDateTime(ans.created_at)}` }),
                        ans.updated_at && ans.updated_at !== ans.created_at
                            ? el("span", { text: `(edited ${formatDateTime(ans.updated_at)})` })
                            : null,
                    ]),
                    badges,
                ]),
                bodyEl,
                actions,
                editContainer,
            ]
        );

        answersList.appendChild(card);
    }
}

function configureAnswerForm(doubt) {
    const myAnswerCount = state.currentUser
        ? (doubt.answers || []).filter((a) => a.author_id === state.currentUser.id).length
        : 0;
    const canAnswer =
        state.currentUser &&
        doubt.status === "open" &&
        doubt.asker_id !== state.currentUser.id &&
        myAnswerCount < 2;
    submitAnswerForm.hidden = !canAnswer;
    answerBodyInput.value = "";
    answerCharCounter.textContent = "0 / 4000 (min 20)";
    answerFormMessage.textContent = "";
    if (state.currentUser && doubt.status === "open" && doubt.asker_id !== state.currentUser.id && myAnswerCount >= 2) {
        answersList.appendChild(
            el("p", {
                className: "empty-state-sm",
                text: "You have reached the maximum of 2 answers on this doubt.",
            })
        );
    }
}

answerBodyInput.addEventListener("input", () => {
    answerCharCounter.textContent = `${answerBodyInput.value.length} / 4000 (min 20)`;
});

submitAnswerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = answerBodyInput.value.trim();
    if (body.length < 20) {
        answerFormMessage.textContent = "Answer must be at least 20 characters.";
        return;
    }

    submitAnswerBtn.disabled = true;
    submitAnswerBtn.textContent = "Posting...";
    answerFormMessage.textContent = "";

    try {
        await apiFetch(`/doubts/${state.currentDoubtId}/answers`, {
            method: "POST",
            body: { body },
        });
        showToast("Answer posted successfully!", "success");
        await loadDoubtDetailView(state.currentDoubtId);
    } catch (error) {
        answerFormMessage.textContent = error.message;
    } finally {
        submitAnswerBtn.disabled = false;
        submitAnswerBtn.textContent = "Post Answer";
    }
});

/* ==============================
   ASK A DOUBT MODAL
================================= */
function openAskModal() {
    askDoubtError.textContent = "";
    askDoubtForm.reset();
    doubtBounty.value = "3";
    titleCharCounter.textContent = "0 / 150 (min 10)";
    descCharCounter.textContent = "0 / 3000 (min 20)";
    triedCharCounter.textContent = "0 / 2000 (min 20)";
    if (state.currentUser) {
        modalBountyHint.textContent = `Weekly remaining: ${state.currentUser.current_weekly_bounty_left} pts`;
    }
    askDoubtModal.hidden = false;
}

function closeAskModal() {
    askDoubtModal.hidden = true;
}

[askDoubtBtn, exploreAskBtn, myDoubtsAskBtn].forEach((btn) => {
    btn.addEventListener("click", openAskModal);
});
closeAskModalBtn.addEventListener("click", closeAskModal);
cancelAskModalBtn.addEventListener("click", closeAskModal);

askDoubtModal.addEventListener("click", (event) => {
    if (event.target === askDoubtModal) {
        closeAskModal();
    }
});

doubtTitle.addEventListener("input", () => {
    titleCharCounter.textContent = `${doubtTitle.value.length} / 150 (min 10)`;
});
doubtDescription.addEventListener("input", () => {
    descCharCounter.textContent = `${doubtDescription.value.length} / 3000 (min 20)`;
});
doubtWhatTried.addEventListener("input", () => {
    triedCharCounter.textContent = `${doubtWhatTried.value.length} / 2000 (min 20)`;
});

askDoubtForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const subjectId = Number(doubtSubject.value);
    const bountyPoints = Number(doubtBounty.value);
    const title = doubtTitle.value.trim();
    const description = doubtDescription.value.trim();
    const whatITried = doubtWhatTried.value.trim();

    if (!subjectId) {
        askDoubtError.textContent = "Please select a subject.";
        return;
    }
    if (title.length < 10 || description.length < 20 || whatITried.length < 20) {
        askDoubtError.textContent = "Please meet the minimum character requirements for title, description, and what you tried.";
        return;
    }

    submitDoubtBtn.disabled = true;
    submitDoubtBtn.textContent = "Posting...";
    askDoubtError.textContent = "";

    try {
        const created = await apiFetch("/doubts", {
            method: "POST",
            body: {
                subject_id: subjectId,
                title,
                description,
                what_i_tried: whatITried,
                bounty_points: bountyPoints,
            },
        });
        closeAskModal();
        showToast("Doubt posted successfully!", "success");
        await refreshCurrentUser();
        navigateTo("doubt-detail", { doubtId: created.id });
    } catch (error) {
        askDoubtError.textContent = error.message;
    } finally {
        submitDoubtBtn.disabled = false;
        submitDoubtBtn.textContent = "Post Doubt";
    }
});

/* ==============================
   VIEW: LEADERBOARD
================================= */
async function loadLeaderboardView() {
    clearElement(leaderboardBody);
    leaderboardBody.appendChild(
        el("tr", {}, [el("td", { colSpan: "8", className: "loading-message", text: "Loading leaderboard..." })])
    );

    const params = new URLSearchParams({
        page: String(state.leaderboardPage),
        limit: String(state.leaderboardLimit),
    });
    if (leaderboardWeek.value.trim()) params.set("week", leaderboardWeek.value.trim());
    if (leaderboardCampus.value) params.set("campus_id", leaderboardCampus.value);
    if (leaderboardSubject.value) params.set("subject_id", leaderboardSubject.value);

    try {
        const data = await apiFetch(`/leaderboard?${params.toString()}`);
        leaderboardWeekLabel.textContent = `Rankings for IST week ${data.week}`;
        if (!leaderboardWeek.value) {
            leaderboardWeek.placeholder = data.week;
        }

        clearElement(leaderboardBody);
        const items = data.items || [];
        if (items.length === 0) {
            leaderboardBody.appendChild(
                el("tr", {}, [el("td", { colSpan: "8", className: "empty-state", text: "No leaderboard entries for these filters." })])
            );
        } else {
            for (const entry of items) {
                const rankClass = entry.rank <= 3 ? `rank-badge rank-${entry.rank}` : "rank-badge";
                const studentBtn = el("button", {
                    type: "button",
                    className: "meta-author-btn",
                    text: entry.name,
                    onClick: () => navigateTo("profile", { userId: entry.user_id }),
                });

                const row = el("tr", {}, [
                    el("td", {}, [el("span", { className: rankClass, text: entry.rank })]),
                    el("td", {}, [studentBtn]),
                    el("td", { text: entry.campus_name }),
                    el("td", {}, [el("strong", { text: entry.score })]),
                    el("td", { text: entry.accepted_answers }),
                    el("td", { text: entry.verified_answers }),
                    el("td", { text: entry.upvotes_received }),
                    el("td", { text: entry.distinct_askers_helped }),
                ]);
                leaderboardBody.appendChild(row);
            }
        }

        clearElement(leaderboardPagination);
        if (state.leaderboardPage > 1 || items.length === state.leaderboardLimit) {
            leaderboardPagination.appendChild(
                el("button", {
                    type: "button",
                    className: "secondary-button btn-sm",
                    text: "Previous",
                    disabled: state.leaderboardPage <= 1 ? "disabled" : null,
                    onClick: () => {
                        state.leaderboardPage -= 1;
                        loadLeaderboardView();
                    },
                })
            );
            leaderboardPagination.appendChild(el("span", { text: `Page ${state.leaderboardPage}` }));
            leaderboardPagination.appendChild(
                el("button", {
                    type: "button",
                    className: "secondary-button btn-sm",
                    text: "Next",
                    disabled: items.length < state.leaderboardLimit ? "disabled" : null,
                    onClick: () => {
                        state.leaderboardPage += 1;
                        loadLeaderboardView();
                    },
                })
            );
        }
    } catch (error) {
        clearElement(leaderboardBody);
        leaderboardBody.appendChild(
            el("tr", {}, [el("td", { colSpan: "8", className: "empty-state", text: error.message })])
        );
        showToast(error.message, "error");
    }
}

leaderboardApplyBtn.addEventListener("click", () => {
    state.leaderboardPage = 1;
    loadLeaderboardView();
});

leaderboardResetBtn.addEventListener("click", () => {
    leaderboardWeek.value = "";
    leaderboardCampus.value = "";
    leaderboardSubject.value = "";
    state.leaderboardPage = 1;
    loadLeaderboardView();
});

/* ==============================
   VIEW: USER PROFILE
================================= */
backToMyProfileBtn.addEventListener("click", () => {
    navigateTo("profile", { userId: state.currentUser.id });
});

async function loadProfileView(userId) {
    profileBackBar.hidden = !state.currentUser || userId === state.currentUser.id;
    clearElement(profileHero);
    profileHero.appendChild(el("p", { className: "loading-message", text: "Loading profile..." }));
    clearElement(profileTopSubjects);
    clearElement(profileRecentSolved);

    try {
        const profile = await apiFetch(`/users/${userId}/profile`);

        clearElement(profileHero);
        profileHero.appendChild(
            el("div", { className: "profile-identity" }, [
                el("div", { className: "profile-avatar-lg", text: getInitials(profile.name) }),
                el("div", {}, [
                    el("h1", { text: profile.name }),
                    el("p", { text: `${formatRole(profile.role)} • ${profile.campus_name}` }),
                    el("p", { text: `Member since ${formatDateTime(profile.created_at)}` }),
                ]),
            ])
        );
        profileHero.appendChild(
            el("div", { className: "profile-metrics" }, [
                el("div", { className: "profile-metric" }, [
                    el("strong", { text: profile.total_earned_points }),
                    el("span", { text: "Earned Points" }),
                ]),
                el("div", { className: "profile-metric" }, [
                    el("strong", { text: profile.accepted_answers_count }),
                    el("span", { text: "Accepted Answers" }),
                ]),
                el("div", { className: "profile-metric" }, [
                    el("strong", { text: profile.verified_answers_count }),
                    el("span", { text: "Mentor Verified" }),
                ]),
            ])
        );

        clearElement(profileTopSubjects);
        const subjects = profile.top_subjects_helped || [];
        if (subjects.length === 0) {
            profileTopSubjects.appendChild(el("p", { className: "empty-state-sm", text: "No accepted or verified answers yet." }));
        } else {
            for (const s of subjects) {
                profileTopSubjects.appendChild(
                    el("div", { className: "profile-list-item" }, [
                        el("strong", { text: s.name }),
                        el("span", { className: "badge badge-subject", text: `${s.count} helped` }),
                    ])
                );
            }
        }

        clearElement(profileRecentSolved);
        const solved = profile.recent_solved_doubts || [];
        if (solved.length === 0) {
            profileRecentSolved.appendChild(el("p", { className: "empty-state-sm", text: "No solved doubts recorded yet." }));
        } else {
            for (const item of solved) {
                profileRecentSolved.appendChild(
                    el(
                        "div",
                        {
                            className: "profile-list-item clickable",
                            onClick: () => navigateTo("doubt-detail", { doubtId: item.doubt_id }),
                        },
                        [
                            el("div", {}, [
                                el("strong", { text: item.title }),
                                el("div", { className: "doubt-card-meta" }, [
                                    el("span", { text: item.subject_slug }),
                                    el("span", { text: formatDateTime(item.solved_at) }),
                                ]),
                            ]),
                            el("span", { className: "badge badge-bounty", text: `+${item.bounty_points} pts` }),
                        ]
                    )
                );
            }
        }
    } catch (error) {
        clearElement(profileHero);
        profileHero.appendChild(el("p", { className: "empty-state", text: error.message }));
        showToast(error.message, "error");
    }
}

/* ==============================
   REPORT MODAL
================================= */
function openReportModal(type, id) {
    reportTarget = { type, id };
    reportTargetLabel.textContent = `Reporting ${type} #${id}`;
    reportReasonInput.value = "";
    reportError.textContent = "";
    reportModal.hidden = false;
}

function closeReportModal() {
    reportModal.hidden = true;
}

closeReportModalBtn.addEventListener("click", closeReportModal);
cancelReportModalBtn.addEventListener("click", closeReportModal);
reportModal.addEventListener("click", (event) => {
    if (event.target === reportModal) closeReportModal();
});

reportForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const reason = reportReasonInput.value.trim();
    if (reason.length < 3) {
        reportError.textContent = "Reason must be at least 3 characters.";
        return;
    }

    submitReportBtn.disabled = true;
    submitReportBtn.textContent = "Submitting...";
    reportError.textContent = "";

    try {
        const res = await apiFetch("/reports", {
            method: "POST",
            body: {
                target_type: reportTarget.type,
                target_id: reportTarget.id,
                reason,
            },
        });
        closeReportModal();
        const msg = res.auto_hidden
            ? "Report submitted. Content was auto-hidden after reaching 3 reports."
            : `Report submitted (${res.report_count} open report(s)).`;
        showToast(msg, "success");
        if (state.activeView === "doubt-detail" && state.currentDoubtId) {
            if (res.auto_hidden && reportTarget.type === "doubt" && state.currentUser.role === "member") {
                navigateTo("explore");
            } else {
                await loadDoubtDetailView(state.currentDoubtId);
            }
        }
    } catch (error) {
        reportError.textContent = error.message;
    } finally {
        submitReportBtn.disabled = false;
        submitReportBtn.textContent = "Submit Report";
    }
});

/* ==============================
   VIEW: WEEKLY DIGEST
================================= */
async function loadDigestView() {
    clearElement(digestContent);
    digestContent.appendChild(el("p", { className: "loading-message", text: "Loading weekly digest..." }));

    const params = new URLSearchParams();
    if (digestWeekInput.value.trim()) params.set("week", digestWeekInput.value.trim());
    if (digestCampusSelect.value) params.set("campus_id", digestCampusSelect.value);
    const query = params.toString() ? `?${params.toString()}` : "";

    try {
        const digest = await apiFetch(`/digest${query}`);
        renderDigest(digest);
    } catch (error) {
        clearElement(digestContent);
        digestContent.appendChild(el("p", { className: "empty-state", text: error.message }));
    }
}

function renderDigest(digest) {
    clearElement(digestContent);
    const p = digest.payload || {};
    const scopeLabel = p.campus_id ? `Campus #${p.campus_id}` : "Organisation-wide";
    const medianLabel = p.median_hours_to_accepted_answer !== null && p.median_hours_to_accepted_answer !== undefined
        ? `${p.median_hours_to_accepted_answer} hrs`
        : "—";

    digestContent.appendChild(
        el("p", {
            className: "form-hint",
            text: `Week: ${digest.week_key} • Scope: ${scopeLabel} • Generated: ${formatDateTime(digest.generated_at)}`,
        })
    );

    digestContent.appendChild(
        el("div", { className: "digest-stats-grid" }, [
            el("div", { className: "stat-card" }, [
                el("p", { text: "Total Doubts Posted" }),
                el("h2", { text: p.total_doubts_posted ?? 0 }),
            ]),
            el("div", { className: "stat-card" }, [
                el("p", { text: "Solved Doubts" }),
                el("h2", { text: p.solved_count ?? 0 }),
            ]),
            el("div", { className: "stat-card" }, [
                el("p", { text: "Median Time to Solution" }),
                el("h2", { text: medianLabel }),
            ]),
        ])
    );

    const helpersList = el("div", { className: "profile-list" });
    const helpers = p.top_3_helpers || [];
    if (helpers.length === 0) {
        helpersList.appendChild(el("p", { className: "empty-state-sm", text: "No helpers recorded for this week." }));
    } else {
        helpers.forEach((h) => {
            helpersList.appendChild(
                el("div", { className: "profile-list-item clickable", onClick: () => navigateTo("profile", { userId: h.user_id }) }, [
                    el("strong", { text: `#${h.rank} ${h.name} (${h.campus_name})` }),
                    el("span", { className: "badge badge-solved", text: `${h.score} pts` }),
                ])
            );
        });
    }

    const subjectsList = el("div", { className: "profile-list" });
    const topSubjects = p.top_3_subjects_by_doubt_volume || [];
    if (topSubjects.length === 0) {
        subjectsList.appendChild(el("p", { className: "empty-state-sm", text: "No subject activity recorded for this week." }));
    } else {
        topSubjects.forEach((s) => {
            subjectsList.appendChild(
                el("div", { className: "profile-list-item" }, [
                    el("strong", { text: s.name }),
                    el("span", { className: "badge badge-subject", text: `${s.doubt_count} doubts` }),
                ])
            );
        });
    }

    digestContent.appendChild(
        el("div", { className: "profile-grid" }, [
            el("div", {}, [el("h3", { text: "Top 3 Helpers", style: "margin-bottom: 10px;" }), helpersList]),
            el("div", {}, [el("h3", { text: "Top 3 Subjects by Volume", style: "margin-bottom: 10px;" }), subjectsList]),
        ])
    );
}

loadDigestBtn.addEventListener("click", loadDigestView);

generateDigestBtn.addEventListener("click", async () => {
    const week = digestWeekInput.value.trim() || null;
    const campusId = digestCampusSelect.value ? Number(digestCampusSelect.value) : null;

    generateDigestBtn.disabled = true;
    generateDigestBtn.textContent = "Generating...";
    try {
        const res = await apiFetch("/digest/generate", {
            method: "POST",
            body: { week, campus_id: campusId },
        });
        renderDigest(res);
        showToast("Weekly digest generated!", "success");
    } catch (error) {
        showToast(error.message, "error");
    } finally {
        generateDigestBtn.disabled = false;
        generateDigestBtn.textContent = "Generate / Regenerate Digest";
    }
});

/* ==============================
   VIEW: MODERATION (ADMINS)
================================= */
async function loadModerationView() {
    await Promise.all([loadModerationReports(), loadCollusionFlags()]);
}

async function loadModerationReports() {
    clearElement(moderationReportsList);
    moderationReportsList.appendChild(el("p", { className: "loading-message", text: "Loading open reports..." }));

    try {
        const reports = await apiFetch("/moderation/reports");
        clearElement(moderationReportsList);
        if (!Array.isArray(reports) || reports.length === 0) {
            moderationReportsList.appendChild(el("p", { className: "empty-state", text: "No open abuse reports in your scope." }));
            return;
        }

        for (const r of reports) {
            const actionRow = el("div", { className: "answer-actions" });
            ["hide", "restore", "dismiss"].forEach((resolution) => {
                const btn = el("button", {
                    type: "button",
                    className: resolution === "hide" ? "danger-button btn-sm" : "secondary-button btn-sm",
                    text: resolution.charAt(0).toUpperCase() + resolution.slice(1),
                    onClick: async () => {
                        if (!window.confirm(`Resolve report #${r.id} with "${resolution}"?`)) return;
                        btn.disabled = true;
                        try {
                            const res = await apiFetch(`/moderation/reports/${r.id}/resolve`, {
                                method: "POST",
                                body: { resolution },
                            });
                            showToast(res.message || `Report ${resolution}d.`, "success");
                            await loadModerationReports();
                        } catch (error) {
                            showToast(error.message, "error");
                            btn.disabled = false;
                        }
                    },
                });
                actionRow.appendChild(btn);
            });

            if (r.target_type === "doubt") {
                actionRow.appendChild(
                    el("button", {
                        type: "button",
                        className: "secondary-button btn-sm",
                        text: "Inspect Doubt",
                        onClick: () => navigateTo("doubt-detail", { doubtId: r.target_id }),
                    })
                );
            }

            moderationReportsList.appendChild(
                el("div", { className: "moderation-card" }, [
                    el("div", { className: "moderation-card-top" }, [
                        el("strong", { text: `Report #${r.id} • ${r.target_type.toUpperCase()} #${r.target_id}` }),
                        el("span", { className: "badge badge-open", text: r.status }),
                    ]),
                    el("p", { text: `Author: ${r.author_name || "Unknown"} • Reported ${formatDateTime(r.created_at)}` }),
                    el("p", { text: `Reason: ${r.reason}` }),
                    actionRow,
                ])
            );
        }
    } catch (error) {
        clearElement(moderationReportsList);
        moderationReportsList.appendChild(el("p", { className: "empty-state", text: error.message }));
    }
}

async function loadCollusionFlags() {
    clearElement(moderationFlagsList);
    moderationFlagsList.appendChild(el("p", { className: "loading-message", text: "Loading collusion flags..." }));

    const week = flagsWeekInput.value.trim();
    const query = week ? `?week=${encodeURIComponent(week)}` : "";

    try {
        const res = await apiFetch(`/moderation/flags${query}`);
        const flags = res.flags || [];
        clearElement(moderationFlagsList);
        if (flags.length === 0) {
            moderationFlagsList.appendChild(el("p", { className: "empty-state", text: `No collusion flags found for ${res.week}.` }));
            return;
        }

        for (const f of flags) {
            moderationFlagsList.appendChild(
                el("div", { className: "moderation-card" }, [
                    el("div", { className: "moderation-card-top" }, [
                        el("strong", { text: `${f.user_a_name} ↔ ${f.user_b_name}` }),
                        el("span", { className: "badge badge-expired", text: `Week ${f.week}` }),
                    ]),
                    el("p", {
                        text: `${f.user_a_name} accepted ${f.user_b_name}: ${f.a_accepted_b} times • ${f.user_b_name} accepted ${f.user_a_name}: ${f.b_accepted_a} times`,
                    }),
                ])
            );
        }
    } catch (error) {
        clearElement(moderationFlagsList);
        moderationFlagsList.appendChild(el("p", { className: "empty-state", text: error.message }));
    }
}

refreshModerationBtn.addEventListener("click", loadModerationView);
loadFlagsBtn.addEventListener("click", loadCollusionFlags);

/* ==============================
   VIEW: ORG ADMIN
================================= */
async function loadOrgAdminView() {
    await loadSubjectsForSelects();
    renderAdminSubjectsList();
}

function renderAdminSubjectsList() {
    clearElement(adminSubjectsList);
    if (state.subjects.length === 0) {
        adminSubjectsList.appendChild(el("p", { className: "empty-state-sm", text: "No active subjects." }));
        return;
    }

    for (const s of state.subjects) {
        adminSubjectsList.appendChild(
            el("div", { className: "profile-list-item" }, [
                el("div", {}, [
                    el("strong", { text: `${s.name} ` }),
                    el("span", { className: "badge badge-subject", text: `#${s.id} (${s.slug})` }),
                ]),
                el("button", {
                    type: "button",
                    className: "danger-button btn-sm",
                    text: "Deactivate",
                    onClick: async () => {
                        if (!window.confirm(`Deactivate subject "${s.name}"?`)) return;
                        try {
                            await apiFetch(`/subjects/${s.id}`, {
                                method: "PATCH",
                                body: { is_active: false },
                            });
                            showToast(`Subject "${s.name}" deactivated.`, "success");
                            await loadOrgAdminView();
                        } catch (error) {
                            showToast(error.message, "error");
                        }
                    },
                }),
            ])
        );
    }
}

createCampusForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    createCampusMsg.textContent = "";
    createCampusBtn.disabled = true;
    try {
        const res = await apiFetch("/campuses", {
            method: "POST",
            body: {
                name: newCampusName.value.trim(),
                location: newCampusLocation.value.trim() || null,
            },
        });
        createCampusForm.reset();
        showToast(res.message || "Campus created!", "success");
        await loadCampusesForSelects();
    } catch (error) {
        createCampusMsg.textContent = error.message;
    } finally {
        createCampusBtn.disabled = false;
    }
});

createSubjectForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    createSubjectMsg.textContent = "";
    createSubjectBtn.disabled = true;
    try {
        const res = await apiFetch("/subjects", {
            method: "POST",
            body: {
                name: newSubjectName.value.trim(),
                slug: newSubjectSlug.value.trim(),
            },
        });
        createSubjectForm.reset();
        showToast(res.message || "Subject created!", "success");
        await loadOrgAdminView();
    } catch (error) {
        createSubjectMsg.textContent = error.message;
    } finally {
        createSubjectBtn.disabled = false;
    }
});

reactivateSubjectForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = Number(reactivateSubjectId.value);
    if (!id) return;
    try {
        await apiFetch(`/subjects/${id}`, {
            method: "PATCH",
            body: { is_active: true },
        });
        reactivateSubjectForm.reset();
        showToast(`Subject #${id} activated.`, "success");
        await loadOrgAdminView();
    } catch (error) {
        showToast(error.message, "error");
    }
});

/* ==============================
   BOOTSTRAPPING ON PAGE LOAD
================================= */
async function initApp() {
    await loadCampusesForSelects();
    const token = localStorage.getItem("access_token");
    if (token) {
        try {
            await enterAuthenticatedApp();
        } catch (_error) {
            // 401 handler already resets to login screen
        }
    }
}

document.addEventListener("DOMContentLoaded", initApp);
