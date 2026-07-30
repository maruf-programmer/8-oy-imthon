// PLATFORMA GLOBAL HOLATI (STATE)
let state = {
  token: localStorage.getItem("token") || null,
  user: null,
  theme: localStorage.getItem("theme") || "light",
  currentView: "home",
  selectedCourse: null,
  selectedVideo: null,
  comments: [],
  replyToCommentId: null,
  selectedQuickTagVac: "all",
  selectedQuickTagCv: "all"
};


// API BAZA URL manzillari
const API_URL = ""; // Hozirgi domen orqali chaqiriladi

// DASTUR ISHGA TUSHGANDA
document.addEventListener("DOMContentLoaded", async () => {
  // Temani tiklash
  setTheme(state.theme);

  // Shriftni tiklash
  const savedFont = localStorage.getItem("selectedFont") || "default";
  changeFont(savedFont);

  // Yozuv rangini tiklash
  const savedTextColor = localStorage.getItem("selectedTextColor") || "default";
  changeTextColor(savedTextColor);

  // Parallax 3D effektini sozlash
  init3DParallax();

  // Foydalanuvchini tekshirish
  if (state.token) {
    await fetchUserProfile();
  } else {
    updateAuthUI();
  }

  // Boshlang'ich sahifadagi statistikalarni yuklash
  await loadLandingStats();
  
  // URL dagi AmoCRM callbackni tekshirish
  checkAmoCRMCallback();
});



// 3D PARALLAX EFFECT (Silliq fon va kartochkalar)
function init3DParallax() {
  document.addEventListener("mousemove", (e) => {
    const x = e.clientX / window.innerWidth;
    const y = e.clientY / window.innerHeight;
    
    // Orqa fon aylanalari harakati
    const c1 = document.getElementById("circle1");
    const c2 = document.getElementById("circle2");
    if (c1) c1.style.transform = `translate(${x * 60}px, ${y * 60}px)`;
    if (c2) c2.style.transform = `translate(${-x * 60}px, ${-y * 60}px)`;

    // Bosh sahifadagi 3D Card egilishi (Tilt)
    const card = document.getElementById("heroCard");
    const homeView = document.getElementById("view-home");
    if (card && homeView && homeView.classList.contains("active")) {
      const tiltX = (y - 0.5) * 30; // max 15 daraja
      const tiltY = (0.5 - x) * 30;
      card.style.transform = `perspective(1000px) rotateX(${tiltX}deg) rotateY(${tiltY}deg) scale(1.02)`;
    }
  });
}

// TOAST XABARI (Bildirishnoma chiqarish)
function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.innerText = message;
  toast.className = `toast-msg ${type}`;
  toast.style.display = "block";
  setTimeout(() => {
    toast.style.display = "none";
  }, 4000);
}

function getGoogleDriveFileId(url) {
  if (!url) return null;
  const fileMatch = url.match(/\/file\/d\/([^/]+)/);
  if (fileMatch) return fileMatch[1];

  try {
    const parsed = new URL(url);
    return parsed.searchParams.get("id");
  } catch (error) {
    return null;
  }
}

function normalizeVideoUrl(url) {
  const fileId = getGoogleDriveFileId(url);
  if (fileId) {
    return {
      type: "drive",
      src: `https://drive.google.com/file/d/${fileId}/preview`
    };
  }

  const directVideoPattern = /\.(mp4|webm|ogg|mov)(\?.*)?$/i;
  if (directVideoPattern.test(url)) {
    return { type: "direct", src: url };
  }

  return { type: "iframe", src: url };
}

// MODAL OCHISH / YOPISH
function openModal(modalId) {
  document.getElementById(modalId).style.display = "flex";
}
function closeModal(modalId) {
  document.getElementById(modalId).style.display = "none";
}

// TEMANI O'ZGARTIRISH (Light, Dark, Green, Blue, Purple)
function setTheme(themeName) {
  state.theme = themeName;
  localStorage.setItem("theme", themeName);
  document.documentElement.setAttribute("data-theme", themeName);
  
  const themeSelector = document.getElementById("theme-selector");
  if (themeSelector) {
    themeSelector.value = themeName;
  }
}

// Shrift formatini 5 xil ko'rinishda o'zgartirish (font-family switcher)
function changeFont(fontName) {
  let fontFamily = "'Outfit', sans-serif";
  if (fontName === "system") {
    fontFamily = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";
  } else if (fontName === "algerian") {
    fontFamily = "'Algerian', 'Georgia', 'Times New Roman', serif";
  } else if (fontName === "arial") {
    fontFamily = "Arial, Helvetica, sans-serif";
  } else if (fontName === "arial-black") {
    fontFamily = "'Arial Black', Impact, sans-serif";
  }
  
  // Dynamic CSS style injection to globally override font-family on everything
  let styleEl = document.getElementById("dynamic-font-style");
  if (!styleEl) {
    styleEl = document.createElement("style");
    styleEl.id = "dynamic-font-style";
    document.head.appendChild(styleEl);
  }
  styleEl.innerText = `* { font-family: ${fontFamily} !important; }`;

  const fontSelector = document.getElementById("font-selector");
  if (fontSelector) {
    fontSelector.value = fontName;
  }
  localStorage.setItem("selectedFont", fontName);
}

// Yozuv rangini 4 xil rangga o'zgartirish (+ standart rang)
function changeTextColor(colorName) {
  let primaryColor = "";
  let secondaryColor = "";
  
  if (colorName === "red") {
    primaryColor = "#f43f5e"; // Rose qizil
    secondaryColor = "#fda4af";
  } else if (colorName === "green") {
    primaryColor = "#10b981"; // Emerald yashil
    secondaryColor = "#6ee7b7";
  } else if (colorName === "blue") {
    primaryColor = "#3b82f6"; // Moviy ko'k
    secondaryColor = "#93c5fd";
  } else if (colorName === "orange") {
    primaryColor = "#f59e0b"; // Olovrang sariq
    secondaryColor = "#fcd34d";
  }
  
  const root = document.documentElement;
  if (primaryColor) {
    root.style.setProperty('--text-primary', primaryColor);
    root.style.setProperty('--text-secondary', secondaryColor);
  } else {
    root.style.removeProperty('--text-primary');
    root.style.removeProperty('--text-secondary');
  }
  
  const textColorSelector = document.getElementById("text-color-selector");
  if (textColorSelector) {
    textColorSelector.value = colorName;
  }
  localStorage.setItem("selectedTextColor", colorName);
}



// HTTP SO'ROVLAR UCHUN FETCH HELPER
async function apiRequest(endpoint, method = "GET", data = null, isAuthForm = false) {
  const headers = {};
  
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }

  let body = null;

  if (isAuthForm && data) {
    // OAuth2 Password form uchun xos format (application/x-www-form-urlencoded)
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    const formBody = [];
    for (const property in data) {
      const encodedKey = encodeURIComponent(property);
      const encodedValue = encodeURIComponent(data[property]);
      formBody.push(encodedKey + "=" + encodedValue);
    }
    body = formBody.join("&");
  } else if (data) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(data);
  }

  try {
    const response = await fetch(`${API_URL}/api/${endpoint}`, { method, headers, body });
    if (response.status === 401) {
      logout();
      throw new Error("Autentifikatsiya muddati tugadi.");
    }
    const resData = await response.json();
    if (!response.ok) {
      throw new Error(resData.detail || "Tizim xatoligi yuz berdi.");
    }
    return resData;
  } catch (error) {
    console.error(`Xatolik endpoint [${endpoint}]:`, error);
    throw error;
  }
}

// SAHIFALARNI ALMASHTIRISH (VIEW SWITCHER)
async function switchView(viewName) {
  state.currentView = viewName;
  
  // Barcha panellarni nofaol qilish
  document.querySelectorAll(".view-panel").forEach(panel => panel.classList.remove("active"));
  // Barcha nav-linklarni nofaol qilish
  document.querySelectorAll(".nav-links a").forEach(link => link.classList.remove("active"));

  // Kerakli panelni faollashtirish
  const activePanel = document.getElementById(`view-${viewName}`);
  if (activePanel) activePanel.classList.add("active");

  // Nav linkni faollashtirish
  const activeLink = document.getElementById(`nav-${viewName}`);
  if (activeLink) activeLink.classList.add("active");

  // Sahifa ma'lumotlarini yuklash
  if (viewName === "home") {
    await loadLandingStats();
  } else if (viewName === "courses") {
    await loadCourses();
  } else if (viewName === "teachers") {
    await loadTeachers();
  } else if (viewName === "freelance") {
    await loadFreelanceData();
  } else if (viewName === "profile") {
    await loadProfileData();
  } else if (viewName === "admin") {
    await loadAdminDashboard();
  }
}

// TIZIMGA RO'YXATDAN O'TISH (REGISTER)
async function submitRegister() {
  const name = document.getElementById("reg-name").value.trim();
  const phone = document.getElementById("reg-phone").value.trim();
  const email = document.getElementById("reg-email").value.trim();

  if (!name) {
    return showToast("Ism-familiyangizni kiriting!", "error");
  }

  try {
    const payload = { full_name: name };
    if (email) payload.email = email;
    if (phone) payload.phone = phone;

    const res = await apiRequest("auth/register", "POST", payload);
    
    // Ro'yxatdan o'tish muvaffaqiyatli bo'lsa, modal tarkibini o'zgartirib unga generated login/parolni ko'rsatamiz
    const modalContent = document.getElementById("register-modal-content");
    modalContent.innerHTML = `
      <button class="close-modal" onclick="closeModal('register-modal')">&times;</button>
      <div style="text-align: center; padding: 15px;">
        <span style="font-size: 50px;">🎉</span>
        <h3 style="margin-top: 15px;">Akkauntingiz muvaffaqiyatli yaratildi!</h3>
        <p style="font-size: 13px; color: var(--text-secondary); margin-top: 10px; line-height: 1.5;">
          Tizimga qayta kirish uchun quyidagi takrorlanmaydigan ma'lumotlarni saqlab qo'ying:
        </p>
        
        <div style="background: rgba(251,191,36,0.08); border: 1px solid var(--panel-border); border-radius: 12px; padding: 15px; margin-top: 20px; text-align: left;">
          <div style="margin-bottom: 12px;">
            <span style="font-size: 12px; color: var(--text-secondary); display: block;">Foydalanuvchi nomi (username):</span>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 5px;">
              <strong style="font-family: monospace; font-size: 16px; color: var(--accent-color);" id="gen-username-display">${res.generated_username}</strong>
              <button class="btn btn-secondary" onclick="copyToClipboard('${res.generated_username}')" style="padding: 4px 8px; font-size: 11px;">Nusxalash</button>
            </div>
          </div>
          <div>
            <span style="font-size: 12px; color: var(--text-secondary); display: block;">Parol (password):</span>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 5px;">
              <strong style="font-family: monospace; font-size: 16px; color: var(--accent-color);" id="gen-password-display">${res.generated_password}</strong>
              <button class="btn btn-secondary" onclick="copyToClipboard('${res.generated_password}')" style="padding: 4px 8px; font-size: 11px;">Nusxalash</button>
            </div>
          </div>
        </div>
        
        <button class="btn btn-primary" onclick="autoLoginAfterRegister('${res.generated_username}', '${res.generated_password}')" style="width: 100%; margin-top: 25px; padding: 12px; font-weight: 600;">Tizimga kirish va Davom etish</button>
      </div>
    `;
  } catch (error) {
    showToast(error.message, "error");
  }
}

// Nusxalash va avtomatik login yordamchi funksiyalari
function copyToClipboard(text) {
  navigator.clipboard.writeText(text);
  showToast("Buferga nusxalandi!");
}

async function autoLoginAfterRegister(username, password) {
  try {
    const data = await apiRequest("auth/login", "POST", { username, password }, true);
    state.token = data.access_token;
    localStorage.setItem("token", data.access_token);
    
    // Modalni yopamiz va tarkibini qayta tiklab qo'yamiz (keyingi registratsiya uchun)
    closeModal("register-modal");
    resetRegisterModal();
    
    showToast("Tizimga muvaffaqiyatli kirdingiz!");
    await fetchUserProfile();
    switchView("profile");
  } catch (error) {
    showToast("Avtomatik kirishda xatolik yuz berdi, iltimos login orqali kiring.", "error");
    closeModal("register-modal");
    resetRegisterModal();
    openModal("login-modal");
  }
}

function resetRegisterModal() {
  const modalContent = document.getElementById("register-modal-content");
  modalContent.innerHTML = `
    <button class="close-modal" onclick="closeModal('register-modal')">&times;</button>
    <h3>Yangi hisob yaratish</h3>
    <div style="margin-top: 20px;">
      <div class="form-group">
        <label>Ism-familiyangiz</label>
        <input type="text" class="form-control" id="reg-name" placeholder="Ali Valiyev">
      </div>
      <div class="form-group">
        <label>Telefon raqamingiz (Ixtiyoriy)</label>
        <input type="text" class="form-control" id="reg-phone" placeholder="+998901234567">
      </div>
      <div class="form-group">
        <label>Email manzilingiz (Ixtiyoriy)</label>
        <input type="email" class="form-control" id="reg-email" placeholder="example@mail.com">
      </div>
      <button class="btn btn-primary" style="width: 100%; margin-top: 10px;" onclick="submitRegister()">Ro'yxatdan o'tish</button>
    </div>
  `;
}

// TIZIMGA KIRISH (LOGIN)
async function submitLogin() {
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value.trim();

  if (!username || !password) {
    return showToast("Foydalanuvchi nomi (username) va parolni kiriting!", "error");
  }

  try {
    const data = await apiRequest("auth/login", "POST", { username, password }, true);
    state.token = data.access_token;
    localStorage.setItem("token", data.access_token);
    showToast("Tizimga muvaffaqiyatli kirdingiz!");
    closeModal("login-modal");
    await fetchUserProfile();
    await switchView("home");
  } catch (error) {
    showToast(error.message, "error");
  }
}


// PROFIL MA'LUMOTLARINI OLISH
async function fetchUserProfile() {
  try {
    const userData = await apiRequest("users/me");
    state.user = userData;
    updateAuthUI();
  } catch (error) {
    logout();
  }
}

// CHIQISH (LOGOUT)
function logout() {
  state.token = null;
  state.user = null;
  localStorage.removeItem("token");
  updateAuthUI();
  switchView("home");
  showToast("Hisobdan chiqdingiz.");
}

// AUTH UI HOLATINI YANGILASH
function updateAuthUI() {
  const authBtns = document.getElementById("auth-buttons");
  const profileBadge = document.getElementById("user-profile-badge");
  const navProfile = document.getElementById("nav-profile");
  const navAdmin = document.getElementById("nav-admin");

  if (state.user) {
    authBtns.style.display = "none";
    profileBadge.style.display = "flex";
    document.getElementById("badge-username").innerText = state.user.full_name;
    navProfile.style.display = "block";

    // Admin bo'lsa tugmasini ko'rsatish
    if (state.user.roles && state.user.roles.includes("superadmin")) {
      navAdmin.style.display = "block";
    } else {
      navAdmin.style.display = "none";
    }
  } else {
    authBtns.style.display = "flex";
    profileBadge.style.display = "none";
    navProfile.style.display = "none";
    navAdmin.style.display = "none";
  }
}

// BOSH SAHIFA STATISTIKALARINI YUKLASH
async function loadLandingStats() {
  try {
    // Anonim foydalanuvchilar ham ko'rishi uchun admin/stats emas, balki simulyatsiya qilamiz yoki keshni router stats endpoitidan olamiz.
    // Biz admin dashboard stats orqali ololmaymiz agar user admin bo'lmasa.
    // Shu sababli dynamic tarzda darslar listini olib unga ko'ra hisoblaymiz yoki mock qiymatlar hamda bazadagi kurslar soni bilan yuklaymiz.
    // Soddaligi uchun courses ro'yxatini olib kelamiz
    const courses = await apiRequest("courses");
    
    document.getElementById("stat-courses").innerText = courses.length;
    // Boshqa statistikalar
    document.getElementById("stat-users").innerText = courses.length * 3 + 12;
    document.getElementById("stat-teachers").innerText = Math.max(1, Math.floor(courses.length / 2));
    document.getElementById("stat-certificates").innerText = courses.length * 2 + 5;
  } catch (error) {
    console.log("Statistika yuklash xatosi:", error);
  }
}

// KURSLAR RO'YXATINI YUKLASH
async function loadCourses() {
  const grid = document.getElementById("courses-grid");
  grid.innerHTML = "<p>Yuklanmoqda...</p>";

  const teacherBtnContainer = document.getElementById("teacher-course-btn-container");
  teacherBtnContainer.innerHTML = "";

  // Agar user o'qituvchi bo'lsa "Kurs yaratish" tugmasini chiqaramiz
  if (state.user && state.user.roles && state.user.roles.includes("teacher")) {
    teacherBtnContainer.innerHTML = `<button class="btn btn-primary" onclick="openModal('add-course-modal')">Yangi kurs qo'shish</button>`;
  }

  try {
    const courses = await apiRequest("courses");
    grid.innerHTML = "";
    
    if (courses.length === 0) {
      grid.innerHTML = "<p>Hozircha kurslar mavjud emas.</p>";
      return;
    }

    courses.forEach(c => {
      const card = document.createElement("div");
      card.className = "course-card";
      
      const teacherName = c.teacher ? (c.teacher.full_name || 'O\'qituvchi') : 'O\'qituvchi';
      
      card.innerHTML = `
        <span class="card-tag">${c.price > 0 ? c.price.toLocaleString() + ' UZS' : 'Bepul'}</span>
        <div>
          <h3 class="card-title">${c.title}</h3>
          <p class="card-desc">${c.description ? Object.values(c.description)[0]?.substring(0, 100) + '...' : 'Tavsif yo\'q'}</p>
          <div style="margin-top: 8px; font-size: 13px; color: var(--accent-color); font-weight: 600; display: flex; align-items: center; gap: 6px;">
            <span>👨‍🏫 Muallif:</span> <span>${teacherName}</span>
          </div>
          <small style="color: var(--text-secondary); display: block; margin-top: 4px;">Darslar soni: ${c.videos?.length || 0} ta</small>
        </div>
        <div class="card-footer">
          <span class="price-tag">${c.price > 0 ? c.price.toLocaleString() + ' UZS' : 'Bepul'}</span>
          <button class="btn btn-secondary" onclick="viewCourseDetail(${c.id})">Batafsil</button>
        </div>
      `;
      grid.appendChild(card);
    });
  } catch (error) {
    grid.innerHTML = `<p style="color: var(--danger-color)">Xatolik: ${error.message}</p>`;
  }
}

// O'QITUVCHILAR RO'YXATINI YUKLASH
async function loadTeachers() {
  const grid = document.getElementById("teachers-grid");
  if (!grid) return;
  grid.innerHTML = "<p>Yuklanmoqda...</p>";

  try {
    const teachers = await apiRequest("users/teachers");
    grid.innerHTML = "";

    if (teachers.length === 0) {
      grid.innerHTML = "<p>Hozircha o'qituvchilar ro'yxati mavjud emas.</p>";
      return;
    }

    teachers.forEach(t => {
      const card = document.createElement("div");
      card.className = "course-card";

      const tgUsername = t.telegram_username ? t.telegram_username.replace("@", "") : "";
      const tgLink = tgUsername ? `https://t.me/${tgUsername}` : null;
      const coursesListHtml = t.courses && t.courses.length > 0 
        ? t.courses.map(c => `<span style="background: rgba(99, 102, 241, 0.15); color: var(--accent-color); padding: 4px 8px; border-radius: 6px; font-size: 12px; margin-right: 5px; margin-bottom: 5px; display: inline-block;">📚 ${c.title}</span>`).join('')
        : `<span style="font-size: 12px; color: var(--text-secondary);">Hali kurs yaratilmagan</span>`;

      card.innerHTML = `
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 15px;">
          <div style="width: 50px; height: 50px; border-radius: 50%; background: linear-gradient(135deg, var(--accent-color), #6366f1); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 4px 12px rgba(99,102,241,0.3);">
            👨‍🏫
          </div>
          <div>
            <h3 style="margin: 0; font-size: 18px;">${t.full_name}</h3>
            <span style="font-size: 13px; color: var(--accent-color); font-weight: 600;">${t.specialty}</span>
          </div>
        </div>

        <p style="font-size: 14px; color: var(--text-secondary); margin-bottom: 10px;">
          <strong>Tajribasi:</strong> ${t.experience_years} yil | <strong>Yoshi:</strong> ${t.age} yosh
        </p>

        ${t.bio ? `<p class="card-desc" style="margin-bottom: 12px;">${t.bio}</p>` : ''}

        <div style="margin-top: 10px; margin-bottom: 15px;">
          <small style="display: block; margin-bottom: 5px; color: var(--text-secondary); font-weight: 600;">O'tadigan kurslari:</small>
          <div>${coursesListHtml}</div>
        </div>

        <div class="card-footer" style="margin-top: 15px; border-top: 1px solid var(--panel-border); padding-top: 12px;">
          ${tgLink ? `<a href="${tgLink}" target="_blank" class="btn btn-primary" style="text-decoration: none; width: 100%; text-align: center; display: block;">✈️ Telegramda bog'lanish</a>` : `<span style="font-size: 12px; color: var(--text-secondary);">Telegram kiritilmagan</span>`}
        </div>
      `;
      grid.appendChild(card);
    });
  } catch (error) {
    grid.innerHTML = `<p style="color: var(--danger-color)">Xatolik: ${error.message}</p>`;
  }
}

// KURS DETAILINI KO'RISH
async function viewCourseDetail(courseId) {
  await switchView("course-detail");
  const teacherBlock = document.getElementById("detail-teacher-profile");
  const infoBlock = document.getElementById("detail-course-info");
  const buyContainer = document.getElementById("buy-course-container");
  const sidebar = document.getElementById("course-videos-sidebar");
  
  if (teacherBlock) teacherBlock.innerHTML = "Yuklanmoqda...";
  infoBlock.innerHTML = "Yuklanmoqda...";
  buyContainer.innerHTML = "";
  sidebar.innerHTML = "";

  try {
    const course = await apiRequest(`courses/${courseId}`);
    state.selectedCourse = course;
    
    document.getElementById("detail-course-title").innerText = course.title;

    // O'qituvchi profili blokini render qilish
    if (teacherBlock) {
      if (course.teacher) {
        const t = course.teacher;
        const tgUsername = t.telegram_username ? t.telegram_username.replace("@", "") : "";
        const tgLink = tgUsername ? `https://t.me/${tgUsername}` : null;

        teacherBlock.innerHTML = `
          <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px;">
            <div style="display: flex; align-items: center; gap: 15px;">
              <div style="width: 55px; height: 55px; border-radius: 50%; background: linear-gradient(135deg, var(--accent-color), #6366f1); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 26px; box-shadow: 0 4px 15px rgba(99, 102, 241, 0.4);">
                👨‍🏫
              </div>
              <div>
                <h3 style="margin: 0; font-size: 20px; color: var(--text-primary);">${t.full_name || "O'qituvchi"}</h3>
                <p style="margin: 3px 0 0 0; color: var(--accent-color); font-weight: 600; font-size: 14px;">${t.specialty || "Soha mutaxassisi"}</p>
                <small style="color: var(--text-secondary); font-size: 13px;">⭐ ${t.experience_years || 0} yillik tajriba ${t.address ? " • 📍 " + t.address : ""}</small>
              </div>
            </div>
            <div style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center;">
              ${tgLink ? `<a href="${tgLink}" target="_blank" class="btn btn-primary" style="text-decoration: none; display: inline-flex; align-items: center; gap: 6px; padding: 10px 16px; font-weight: 600;">✈️ Telegramda yozish (${t.telegram_username})</a>` : ''}
              ${t.phone ? `<a href="tel:${t.phone}" class="btn btn-secondary" style="text-decoration: none; padding: 10px 16px;">📞 ${t.phone}</a>` : ''}
            </div>
          </div>
          ${t.bio ? `<div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--panel-border); font-size: 14px; color: var(--text-secondary); line-height: 1.5;">💬 <strong>O'qituvchi haqida:</strong> ${t.bio}</div>` : ''}
        `;
      } else {
        teacherBlock.innerHTML = "<p style='color: var(--text-secondary);'>O'qituvchi profili kiritilmagan.</p>";
      }
    }

    // Tavsif qismlarini chiroyli qilib chiqaramiz
    let descHtml = `<h4>Kurs haqida batafsil</h4>`;
    if (course.description && typeof course.description === "object") {
      for (const [key, value] of Object.entries(course.description)) {
        descHtml += `<div style="margin-top: 15px;"><strong>📌 ${key}:</strong> <p style="margin-top: 5px; line-height: 1.5; color: var(--text-secondary);">${value}</p></div>`;
      }
    } else {
      descHtml += "<p>Tavsif berilmagan.</p>";
    }
    infoBlock.innerHTML = descHtml;

    // Foydalanuvchi kursni sotib olganmi yoki o'zi yaratganmi?
    // Buning uchun videolarni tekshiramiz (agar bitta qulflangan videoning drive linki yashirilmagan bo'lsa demak huquqi bor)
    const hasAccess = course.videos.some(v => v.is_locked && v.google_drive_link !== "Sotib olingandan keyin ochiladi!");
    
    if (course.price > 0 && !hasAccess) {
      buyContainer.innerHTML = `<button class="btn btn-primary" onclick="buyCourse(${course.id})">Kursni sotib olish (${course.price.toLocaleString()} UZS)</button>`;
    } else {
      buyContainer.innerHTML = `<span style="color: var(--success-color); font-weight: bold; font-size: 16px;">✓ Kirish huquqi faol</span>`;
    }

    // Videolar ro'yxatini render qilish
    renderVideoSidebar(course.videos, hasAccess);

  } catch (error) {
    showToast(error.message, "error");
  }
}

// VIDEOLAR RO'YXATINI RENDER QILISH (SIDEBAR)
function renderVideoSidebar(videos, hasAccess) {
  const sidebar = document.getElementById("course-videos-sidebar");
  sidebar.innerHTML = "";

  if (videos.length === 0) {
    sidebar.innerHTML = "<p>Ushbu kursda darslar hali yuklanmagan.</p>";
    document.getElementById("player-container").innerHTML = `
      <div class="video-placeholder-locked" style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);">
        <span style="font-size: 50px;">🎞️</span>
        <h3 style="margin-top:10px;">Darslar mavjud emas</h3>
        <p style="color: var(--text-secondary); margin-top: 8px;">Ushbu kursda hozircha dars videosi mavjud emas.</p>
      </div>
    `;
    return;
  }

  // Tartib bo'yicha saralaymiz
  videos.sort((a, b) => a.order - b.order);

  videos.forEach(v => {
    const item = document.createElement("div");
    item.className = "video-item";
    item.onclick = () => selectVideo(v);

    const isLocked = v.is_locked && !hasAccess;
    item.innerHTML = `
      <div>
        <strong>${v.order}. ${v.title}</strong>
        <div style="font-size: 12px; color: var(--text-secondary); margin-top: 4px;">
          ${v.is_locked ? "🔒 Pullik" : "🔓 Ochiq dars"}
        </div>
      </div>
      <span>${isLocked ? "🔒" : "▶"}</span>
    `;
    sidebar.appendChild(item);
  });

  // Birinchi videoni avtomatik tanlaymiz
  selectVideo(videos[0]);
}

// VIDEO DARSNI TANLASH VA PLAYERNI YANGILASH
function selectVideo(video) {
  state.selectedVideo = video;
  
  // Faol elementni CSS bilan belgilaymiz
  document.querySelectorAll(".video-item").forEach(item => {
    item.classList.remove("active");
    if (item.innerText.includes(video.title)) {
      item.classList.add("active");
    }
  });

  const playerContainer = document.getElementById("player-container");
  
  // Video havolasini tekshirish
  const isLocked = video.is_locked && video.google_drive_link === "Sotib olingandan keyin ochiladi!";
  const isMock = !video.google_drive_link || video.google_drive_link.includes("mock") || video.google_drive_link.includes("dummy");

  if (isLocked) {
    playerContainer.innerHTML = `
      <div class="video-placeholder-locked">
        <span>🔒</span>
        <h3>Ushbu dars qulflangan!</h3>
        <p>Ko'rish uchun kursni sotib oling yoki boshqa bepul darslarni tanlang.</p>
      </div>
    `;
  } else if (isMock) {
    playerContainer.innerHTML = `
      <div class="video-placeholder-locked" style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);">
        <span style="font-size: 50px;">🎞️</span>
        <h3 style="margin-top:10px;">Dars videosi mavjud emas</h3>
        <p style="color: var(--text-secondary); margin-top: 8px;">Ushbu dars videosi hali yuklanmagan yoki o'chirilgan.</p>
      </div>
    `;
  } else {
    const normalized = normalizeVideoUrl(video.google_drive_link);

    if (normalized.type === "direct") {
      playerContainer.innerHTML = `
        <video src="${normalized.src}" width="100%" height="100%" controls style="background:#000;"></video>
      `;
    } else {
      playerContainer.innerHTML = `
        <iframe src="${normalized.src}" width="100%" height="100%" allow="autoplay" allowfullscreen style="border:none;"></iframe>
      `;
    }
  }

  // Izohlarni yuklash
  loadComments(video.id);
}

// IZOHLARNI YUKLASH (COMMENTS)
async function loadComments(videoId) {
  const commentList = document.getElementById("video-comments-list");
  const countSpan = document.getElementById("comments-count");
  commentList.innerHTML = "Izohlar yuklanmoqda...";

  try {
    const comments = await apiRequest(`comments/video/${videoId}`);
    state.comments = comments;
    
    // Jami izohlar va reply sonini hisoblaymiz
    let totalCount = comments.length + comments.reduce((acc, c) => acc + (c.replies?.length || 0), 0);
    countSpan.innerText = totalCount;

    commentList.innerHTML = "";
    if (comments.length === 0) {
      commentList.innerHTML = "<p>Hozircha izohlar yo'q. Birinchi bo'lib fikr bildiring!</p>";
      return;
    }

    comments.forEach(c => {
      const node = renderCommentNode(c);
      commentList.appendChild(node);
    });
  } catch (error) {
    commentList.innerHTML = `<p style="color: var(--danger-color)">Komentariyalarni yuklash xatosi: ${error.message}</p>`;
  }
}

// BITTA IZOHNi (REPLIES BILAN) HTML QILISH
function renderCommentNode(comment) {
  const card = document.createElement("div");
  card.className = "comment-node";
  
  const dateStr = new Date(comment.created_at).toLocaleString();
  
  card.innerHTML = `
    <div class="comment-meta">
      <span class="comment-author">${comment.user.full_name}</span>
      <span>${dateStr}</span>
    </div>
    <div class="comment-body">${comment.text}</div>
    <div class="comment-actions">
      <button class="comment-reply-btn" onclick="initReplyComment(${comment.id})">🗨 Javob berish</button>
    </div>
  `;

  // Agar javoblar bo'lsa ularni ham render qilamiz
  if (comment.replies && comment.replies.length > 0) {
    const repliesContainer = document.createElement("div");
    repliesContainer.className = "comment-replies";
    
    comment.replies.forEach(r => {
      const replyNode = document.createElement("div");
      replyNode.className = "comment-node";
      const rDateStr = new Date(r.created_at).toLocaleString();
      
      replyNode.innerHTML = `
        <div class="comment-meta">
          <span class="comment-author">${r.user?.full_name || "O'qituvchi"}</span>
          <span>${rDateStr}</span>
        </div>
        <div class="comment-body">${r.text}</div>
      `;
      repliesContainer.appendChild(replyNode);
    });
    
    card.appendChild(repliesContainer);
  }

  return card;
}

// REPLY TIZIMINI FAOL QILISH
function initReplyComment(commentId) {
  state.replyToCommentId = commentId;
  const textInput = document.getElementById("new-comment-text");
  textInput.focus();
  textInput.value = `@Javob: `;
}

// IZOH JO'NATISH (YUBORISH)
async function submitComment() {
  if (!state.token) {
    return showToast("Fikr qoldirish uchun tizimga kiring!", "error");
  }

  const textInput = document.getElementById("new-comment-text");
  let text = textInput.value.trim();

  if (!text) {
    return showToast("Izoh matnini kiriting!", "error");
  }

  let parentId = null;
  if (state.replyToCommentId && text.startsWith("@Javob: ")) {
    parentId = state.replyToCommentId;
    text = text.replace("@Javob: ", "").trim();
  }

  try {
    await apiRequest("comments", "POST", {
      video_id: state.selectedVideo.id,
      text: text,
      parent_comment_id: parentId
    });
    
    showToast("Izohingiz qo'shildi!");
    textInput.value = "";
    state.replyToCommentId = null;
    await loadComments(state.selectedVideo.id);
  } catch (error) {
    showToast(error.message, "error");
  }
}

// KURSNI SOTIB OLISH
async function buyCourse(courseId) {
  if (!state.token) {
    return showToast("Kursni sotib olish uchun avval tizimga kiring!", "error");
  }

  try {
    await apiRequest(`purchases/${courseId}`, "POST");
    showToast("Kurs muvaffaqiyatli sotib olindi! Barcha videolar ochildi.");
    await viewCourseDetail(courseId);
  } catch (error) {
    showToast(error.message, "error");
  }
}

// FREELANCE TABS BOSHQARUVI (Cloz.uz uslubida)
function switchFreelanceTab(tabName) {
  const candHero = document.getElementById("freelance-candidate-hero");
  const candBody = document.getElementById("freelance-candidate-body");
  const empHero = document.getElementById("freelance-employer-hero");
  const empBody = document.getElementById("freelance-employer-body");
  
  const tabCand = document.getElementById("tab-candidate");
  const tabEmp = document.getElementById("tab-employer");

  if (tabName === "candidate") {
    candHero.style.display = "block";
    candBody.style.display = "grid";
    empHero.style.display = "none";
    empBody.style.display = "none";
    
    tabCand.classList.add("active");
    tabEmp.classList.remove("active");
    loadVacancies();
  } else {
    candHero.style.display = "none";
    candBody.style.display = "none";
    empHero.style.display = "block";
    empBody.style.display = "grid";
    
    tabCand.classList.remove("active");
    tabEmp.classList.add("active");
    loadCVs();
  }
}

// FREELANCE MA'LUMOTLARINI YUKLASH
async function loadFreelanceData() {
  // Boshlang'ich holatda qaysi tab faolligiga qarab yuklaymiz
  const activeTab = document.getElementById("tab-candidate").classList.contains("active") ? "candidate" : "employer";
  switchFreelanceTab(activeTab);
}

// TEG PARSER (Vakansiya va CVlardagi maxsus teglarni aniqlash uchun)
function parseTags(text) {
  const result = { gender: "Farqi yo'q", tajribasiz: false, talaba: false, smenali: false, format: "Online" };
  if (!text) return result;
  
  // Maxsus format: #tags: [Jins: Ayol, Tajribasiz, Talaba, Smenali, Format: Online]
  const match = text.match(/#tags:\s*\[(.*?)\]/);
  if (match) {
    const tagString = match[1];
    if (tagString.includes("Jins: Ayol")) result.gender = "Ayollar uchun";
    else if (tagString.includes("Jins: Erkak")) result.gender = "Erkaklar uchun";
    
    result.tajribasiz = tagString.includes("Tajribasiz");
    result.talaba = tagString.includes("Talaba");
    result.smenali = tagString.includes("Smenali");
    
    if (tagString.includes("Format: Office")) result.format = "Office";
    else result.format = "Online";
  } else {
    // Agar maxsus tag bo'lmasa - matndan kalit so'zlarni qidiradi
    const lower = text.toLowerCase();
    if (lower.includes("ayol") || lower.includes("ayollar") || lower.includes("qizlar")) {
      result.gender = "Ayollar uchun";
    } else if (lower.includes("erkak") || lower.includes("yigitlar")) {
      result.gender = "Erkaklar uchun";
    }
    
    if (lower.includes("tajribasiz") || lower.includes("shogird") || lower.includes("tajriba talab qilinmaydi")) {
      result.tajribasiz = true;
    }
    if (lower.includes("talaba") || lower.includes("student") || lower.includes("o'quvchi")) {
      result.talaba = true;
    }
    if (lower.includes("smena") || lower.includes("smenali") || lower.includes("kechki") || lower.includes("shift")) {
      result.smenali = true;
    }
    
    if (lower.includes("office") || lower.includes("ofis") || lower.includes("offline") || lower.includes("oflayn")) {
      result.format = "Office";
    } else {
      result.format = "Online";
    }
  }
  return result;
}

// CLOZ.UZ USLUBIDAGI TEZKOR FILTRLARNI TOGGLE QILISH
function toggleQuickTag(type, tag) {
  if (type === "vac") {
    state.selectedQuickTagVac = tag;
    
    // Tugmalar uslublarini yangilash
    document.querySelectorAll("#freelance-candidate-body .quick-tag-btn").forEach(btn => {
      btn.classList.remove("active");
      btn.style.background = "var(--panel-bg)";
      btn.style.color = "var(--text-primary)";
      btn.style.border = "1px solid var(--panel-border)";
    });
    
    const activeBtn = document.getElementById(`qtag-vac-${tag}`);
    if (activeBtn) {
      activeBtn.classList.add("active");
      activeBtn.style.background = "var(--accent-color)";
      activeBtn.style.color = "#fff";
      activeBtn.style.border = "none";
    }
    loadVacancies();
  } else {
    state.selectedQuickTagCv = tag;
    
    // Tugmalar uslublarini yangilash
    document.querySelectorAll("#freelance-employer-body .quick-tag-btn").forEach(btn => {
      btn.classList.remove("active");
      btn.style.background = "var(--panel-bg)";
      btn.style.color = "var(--text-primary)";
      btn.style.border = "1px solid var(--panel-border)";
    });
    
    const activeBtn = document.getElementById(`qtag-cv-${tag}`);
    if (activeBtn) {
      activeBtn.classList.add("active");
      activeBtn.style.background = "var(--accent-color)";
      activeBtn.style.color = "#fff";
      activeBtn.style.border = "none";
    }
    loadCVs();
  }
}

// VAKANSIYALARNI YUKLASH (Ish Qidiruvchi uchun)
async function loadVacancies() {
  const container = document.getElementById("vacancies-list");
  container.innerHTML = "Yuklanmoqda...";
  
  const searchInput = document.getElementById("filter-vacancy-search").value.trim().toLowerCase();
  const regionSelect = document.getElementById("filter-vacancy-region").value;
  const salaryInput = document.getElementById("filter-vac-salary").value.trim().toLowerCase();
  const clientInput = document.getElementById("filter-vac-client").value.trim().toLowerCase();

  try {
    const list = await apiRequest("freelance/vacancies");
    container.innerHTML = "";

    // 1. Dastlab barcha e'lonlar bo'yicha hisoblagichlarni yangilaymiz (Cloz.uz tepasidagi sonlar)
    let countTajribasiz = 0;
    let countAyollar = 0;
    let countErkaklar = 0;
    let countTalabalar = 0;
    let countSmenali = 0;

    list.forEach(v => {
      const tags = parseTags(v.description);
      if (tags.tajribasiz) countTajribasiz++;
      if (tags.gender === "Ayollar uchun") countAyollar++;
      if (tags.gender === "Erkaklar uchun") countErkaklar++;
      if (tags.talaba) countTalabalar++;
      if (tags.smenali) countSmenali++;
    });

    document.getElementById("count-vac-tajribasiz").innerText = countTajribasiz;
    document.getElementById("count-vac-ayollar").innerText = countAyollar;
    document.getElementById("count-vac-erkaklar").innerText = countErkaklar;
    document.getElementById("count-vac-talabalar").innerText = countTalabalar;
    document.getElementById("count-vac-smenali").innerText = countSmenali;

    // 2. Qidiruv, yon panel va tepadagi tezkor teglar bo'yicha filtrlaymiz
    const filteredList = list.filter(v => {
      const matchSearch = !searchInput || 
        v.description.toLowerCase().includes(searchInput) || 
        (v.client_name && v.client_name.toLowerCase().includes(searchInput));
        
      const matchRegion = !regionSelect || (
        regionSelect === "Masofadan" ? 
          v.description.toLowerCase().includes("masofadan") || v.description.toLowerCase().includes("remote") : 
          v.description.toLowerCase().includes(regionSelect.toLowerCase()) || (v.client_name && v.client_name.toLowerCase().includes(regionSelect.toLowerCase()))
      );
      
      const matchSalary = !salaryInput || v.price.toLowerCase().includes(salaryInput);
      const matchClient = !clientInput || (v.client_name && v.client_name.toLowerCase().includes(clientInput));
      
      const baseMatch = matchSearch && matchRegion && matchSalary && matchClient;
      if (!baseMatch) return false;

      // Cloz.uz quick-tag filtri
      if (state.selectedQuickTagVac === "all") return true;
      const tags = parseTags(v.description);
      if (state.selectedQuickTagVac === "tajribasiz") return tags.tajribasiz;
      if (state.selectedQuickTagVac === "ayollar") return tags.gender === "Ayollar uchun" || tags.gender === "Farqi yo'q";
      if (state.selectedQuickTagVac === "erkaklar") return tags.gender === "Erkaklar uchun" || tags.gender === "Farqi yo'q";
      if (state.selectedQuickTagVac === "talabalar") return tags.talaba;
      if (state.selectedQuickTagVac === "smenali") return tags.smenali;
      
      return true;
    });

    if (filteredList.length === 0) {
      container.innerHTML = "<p style='color: var(--text-secondary); padding:20px;'>Mos ish e'lonlari topilmadi.</p>";
      return;
    }

    filteredList.forEach(v => {
      const card = document.createElement("div");
      card.className = "glass-panel";
      card.style.position = "relative";
      card.style.padding = "25px";
      card.style.marginBottom = "15px";
      card.style.border = "1px solid var(--panel-border)";
      card.style.borderRadius = "20px";
      card.style.boxShadow = "0 4px 20px var(--shadow-color)";
      card.style.transition = "all 0.3s ease";
      
      const dateStr = new Date(v.created_at).toLocaleDateString();
      const isHot = v.id % 2 === 0;
      
      // Matndan teglarni tozalaymiz (vizual chiroyli chiqishi uchun)
      const displayDesc = v.description.split("\n#tags:")[0];
      const tags = parseTags(v.description);
      
      card.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 15px;">
          <div style="flex: 1;">
            <h4 style="font-size: 18px; font-weight: 700; color: var(--text-primary); margin-bottom: 8px;">
              ${displayDesc.split('.')[0]}
            </h4>
            <div style="display: flex; flex-wrap: wrap; gap: 15px; font-size: 13px; color: var(--text-secondary); margin-bottom: 12px; font-weight: 500;">
              <span>🏢 ${v.client_name || 'Anonim Buyurtmachi'}</span>
              <span>📍 Toshkent (${tags.format})</span>
              <span>💰 ${v.price || 'Kelishiladi'}</span>
            </div>
            <p style="font-size: 13px; line-height: 1.6; color: var(--text-secondary); margin-bottom: 15px;">
              ${displayDesc}
            </p>
            <!-- Badges -->
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              <span style="background: rgba(251,191,36,0.12); color: var(--accent-color); border: 1px solid rgba(251,191,36,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">Shartnoma</span>
              ${tags.format === "Office" ? 
                `<span style="background: rgba(244,63,94,0.12); color: #f43f5e; border: 1px solid rgba(244,63,94,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">Office</span>` : 
                `<span style="background: rgba(56,189,248,0.12); color: #38bdf8; border: 1px solid rgba(56,189,248,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">Online</span>`
              }
              
              ${tags.gender !== "Farqi yo'q" ? `<span style="background: rgba(16,185,129,0.12); color: #10b981; border: 1px solid rgba(16,185,129,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">👩‍💻 ${tags.gender}</span>` : ''}
              ${tags.tajribasiz ? `<span style="background: rgba(34,197,94,0.12); color: #22c55e; border: 1px solid rgba(34,197,94,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">🌱 Tajribasiz</span>` : ''}
              ${tags.talaba ? `<span style="background: rgba(168,85,247,0.12); color: #a855f7; border: 1px solid rgba(168,85,247,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">🎓 Talabalar</span>` : ''}
              ${tags.smenali ? `<span style="background: rgba(236,72,153,0.12); color: #ec4899; border: 1px solid rgba(236,72,153,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">🔄 Smenali</span>` : ''}
            </div>
          </div>
          
          <div style="text-align: right; min-width: 100px;">
            ${isHot ? `<span style="background: var(--danger-color); color: #fff; font-size: 10px; padding: 4px 10px; border-radius: 12px; font-weight: 700; box-shadow:0 2px 8px rgba(229,57,53,0.3);">Hali qaynoq 🔥</span>` : ''}
            <div style="font-size: 11px; color: var(--text-secondary); margin-top: 10px; font-weight: 500;">📅 ${dateStr}</div>
          </div>
        </div>
        
        <div style="margin-top: 20px; padding-top: 15px; border-top: 1px solid var(--panel-border); display: flex; justify-content: space-between; align-items: center; font-size: 13px;">
          <span style="font-weight: 600; color: var(--text-primary); font-size:14px;">📞 Muloqot: ${v.phone} ${v.telegram_username ? ' | ✈ ' + v.telegram_username : ''}</span>
          <div style="display: flex; gap: 8px;">
            <button class="btn btn-primary" onclick="openVacancyDetails(${v.id})" style="font-size: 12px; padding: 6px 16px; border-radius: 15px; font-weight: 600; border: none;">Batafsil</button>
            <button class="btn btn-secondary" onclick="contactSeller('${v.phone}', '${v.telegram_username || ''}')" style="font-size: 12px; padding: 6px 16px; border-radius: 15px;">Bog'lanish</button>
          </div>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (error) {
    container.innerHTML = `<p style="color: var(--danger-color)">Xatolik: ${error.message}</p>`;
  }
}

// BOG'LANISH TUGMASI UCHUN YORDAMCHI FUNKSIYA
function contactSeller(phone, telegram) {
  const msg = `Aloqa ma'lumotlari:\n📞 Tel: ${phone}` + (telegram ? `\n✈ Telegram: ${telegram}` : '');
  showToast(msg);
}

// BATAFSIL VAKANSIYA OYNANI OCHISH (CLOZ.UZ USLUBIDA)
async function openVacancyDetails(id) {
  try {
    const list = await apiRequest("freelance/vacancies");
    const v = list.find(item => item.id === id);
    if (!v) return showToast("Vakansiya topilmadi!", "error");

    const tags = parseTags(v.description);
    const displayDesc = v.description.split("\n#tags:")[0];

    // Elementlarni to'ldiramiz
    document.getElementById("det-title-crumb").innerText = displayDesc.split(".")[0];
    document.getElementById("det-title").innerText = displayDesc.split(".")[0];
    document.getElementById("det-date").innerText = "📅 " + new Date(v.created_at).toLocaleDateString();
    document.getElementById("det-location").innerText = `📍 Toshkent (${tags.format})`;
    document.getElementById("det-price").innerText = `Maosh: ${v.price || 'Kelishiladi'}`;
    document.getElementById("det-client").innerText = v.client_name || 'Anonim Buyurtmachi';
    document.getElementById("det-format").innerText = tags.format;
    document.getElementById("det-gender").innerText = tags.gender;
    document.getElementById("det-description-text").innerText = displayDesc;

    // Aloqa tugmasi
    const contactBtn = document.getElementById("det-contact-btn");
    contactBtn.onclick = () => {
      contactSeller(v.phone, v.telegram_username);
    };

    // O'xshash vakansiyalar (O'zidan tashqari 2 ta tasodifiy e'lon)
    const similarContainer = document.getElementById("det-similar-vacancies");
    similarContainer.innerHTML = "";

    const similarList = list.filter(item => item.id !== id).slice(0, 2);

    if (similarList.length === 0) {
      similarContainer.innerHTML = "<p style='color: var(--text-secondary); font-size:13px;'>Hozircha o'xshash vakansiyalar topilmadi.</p>";
    } else {
      similarList.forEach(sim => {
        const simTags = parseTags(sim.description);
        const simDescClean = sim.description.split("\n#tags:")[0];
        
        const simCard = document.createElement("div");
        simCard.style.cssText = "background: var(--input-bg); border: 1px solid var(--panel-border); padding: 15px; border-radius: 16px; cursor: pointer; transition: all 0.2s;";
        simCard.onclick = () => {
          openVacancyDetails(sim.id);
        };
        simCard.onmouseenter = () => {
          simCard.style.borderColor = "var(--accent-color)";
        };
        simCard.onmouseleave = () => {
          simCard.style.borderColor = "var(--panel-border)";
        };
        
        simCard.innerHTML = `
          <h4 style="font-size: 14px; font-weight: 700; color: var(--text-primary); margin-bottom: 6px;">${simDescClean.split(".")[0]}</h4>
          <div style="font-size: 11px; color: var(--text-secondary); margin-bottom: 8px;">🏢 ${sim.client_name || 'Anonim'}</div>
          <div style="display:flex; justify-content: space-between; align-items: center; font-size: 11px; font-weight: 600; color: var(--accent-color);">
            <span>💰 ${sim.price || 'Kelishiladi'}</span>
            <span style="background: rgba(251,191,36,0.1); padding: 2px 6px; border-radius: 8px; font-size: 9px; color: var(--accent-color);">${simTags.format}</span>
          </div>
        `;
        similarContainer.appendChild(simCard);
      });
    }

    openModal("vacancy-details-modal");
  } catch (error) {
    showToast(error.message, "error");
  }
}

// CVLARNI YUKLASH (Ish Beruvchilar uchun Nomzodlar ro'yxati)
async function loadCVs() {
  const container = document.getElementById("cvs-list");
  container.innerHTML = "Yuklanmoqda...";

  const specialtyInput = document.getElementById("filter-cv-specialty").value.trim().toLowerCase();
  const experienceSelect = document.getElementById("filter-cv-experience").value;

  try {
    const list = await apiRequest("freelance/cvs");
    container.innerHTML = "";

    // 1. Barcha CVlar bo'yicha counts hisoblaymiz
    let countTajribasiz = 0;
    let countAyollar = 0;
    let countErkaklar = 0;
    let countTalabalar = 0;
    let countSmenali = 0;

    list.forEach(c => {
      const tags = parseTags(c.previous_work);
      if (c.experience === "Tajriba yo'q" || tags.tajribasiz) countTajribasiz++;
      if (tags.gender === "Ayollar uchun") countAyollar++;
      if (tags.gender === "Erkaklar uchun") countErkaklar++;
      if (tags.talaba) countTalabalar++;
      if (tags.smenali) countSmenali++;
    });

    document.getElementById("count-cv-tajribasiz").innerText = countTajribasiz;
    document.getElementById("count-cv-ayollar").innerText = countAyollar;
    document.getElementById("count-cv-erkaklar").innerText = countErkaklar;
    document.getElementById("count-cv-talabalar").innerText = countTalabalar;
    document.getElementById("count-cv-smenali").innerText = countSmenali;

    // 2. Qidiruv va tezkor filtrlar bo'yicha saralash
    const filteredList = list.filter(c => {
      const matchSpecialty = !specialtyInput || 
        c.specialty.toLowerCase().includes(specialtyInput) || 
        c.previous_work.toLowerCase().includes(specialtyInput) ||
        c.full_name.toLowerCase().includes(specialtyInput);
        
      const matchExperience = !experienceSelect || c.experience === experienceSelect;
      const baseMatch = matchSpecialty && matchExperience;
      if (!baseMatch) return false;

      // Cloz.uz quick-tag filtri
      if (state.selectedQuickTagCv === "all") return true;
      const tags = parseTags(c.previous_work);
      if (state.selectedQuickTagCv === "tajribasiz") return c.experience === "Tajriba yo'q" || tags.tajribasiz;
      if (state.selectedQuickTagCv === "ayollar") return tags.gender === "Ayollar uchun";
      if (state.selectedQuickTagCv === "erkaklar") return tags.gender === "Erkaklar uchun";
      if (state.selectedQuickTagCv === "talabalar") return tags.talaba;
      if (state.selectedQuickTagCv === "smenali") return tags.smenali;
      
      return true;
    });

    if (filteredList.length === 0) {
      container.innerHTML = "<p style='color: var(--text-secondary); padding:20px;'>Mos keladigan nomzodlar topilmadi.</p>";
      return;
    }

    filteredList.forEach(c => {
      const card = document.createElement("div");
      card.className = "glass-panel";
      card.style.position = "relative";
      card.style.padding = "25px";
      card.style.marginBottom = "15px";
      card.style.border = "1px solid var(--panel-border)";
      card.style.borderRadius = "20px";
      card.style.boxShadow = "0 4px 20px var(--shadow-color)";
      card.style.transition = "all 0.3s ease";
      
      const dateStr = new Date(c.created_at).toLocaleDateString();
      const tags = parseTags(c.previous_work);
      const displayPrevWork = c.previous_work.split("\n#tags:")[0];
      
      card.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 15px;">
          <div style="flex: 1;">
            <h4 style="font-size: 18px; font-weight: 700; color: var(--text-primary); margin-bottom: 6px;">
              ${c.full_name} (${c.age} yosh)
            </h4>
            <h5 style="color: var(--accent-color); font-weight: 600; margin-bottom: 12px; font-size: 14px;">
              🎯 Mutaxassislik: ${c.specialty}
            </h5>
            <p style="font-size: 13px; line-height: 1.6; color: var(--text-secondary); margin-bottom: 15px;">
              <strong>Portfolio/Loyiha tavsifi:</strong> ${displayPrevWork}
            </p>
            <div style="font-size: 14px; font-weight: 700; color: var(--text-primary); margin-bottom: 15px;">
              💰 Kutilayotgan oylik maosh: ${c.expected_salary}
            </div>
            
            <!-- Badges -->
            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
              <span style="background: rgba(16,185,129,0.12); color: #10b981; border: 1px solid rgba(16,185,129,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600; display: inline-block; margin-top:0;">
                ${c.experience} tajriba
              </span>
              <span style="background: rgba(59,130,246,0.12); color: #3b82f6; border: 1px solid rgba(59,130,246,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">Jinsi: ${tags.gender === "Ayollar uchun" ? 'Ayol' : 'Erkak'}</span>
              ${tags.talaba ? `<span style="background: rgba(168,85,247,0.12); color: #a855f7; border: 1px solid rgba(168,85,247,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">🎓 Talaba</span>` : ''}
              ${tags.smenali ? `<span style="background: rgba(236,72,153,0.12); color: #ec4899; border: 1px solid rgba(236,72,153,0.2); font-size: 11px; padding: 4px 10px; border-radius: 15px; font-weight: 600;">🔄 Smenali</span>` : ''}
            </div>
          </div>
          
          <div style="text-align: right; min-width: 100px;">
            <div style="font-size: 11px; color: var(--text-secondary); font-weight: 500;">📅 ${dateStr}</div>
          </div>
        </div>
        
        <div style="margin-top: 20px; padding-top: 15px; border-top: 1px solid var(--panel-border); display: flex; justify-content: space-between; align-items: center; font-size: 13px;">
          <span style="font-weight: 600; color: var(--text-primary); font-size:14px;">📞 Aloqa: ${c.phone} ${c.telegram_username ? ' | ✈ ' + c.telegram_username : ''}</span>
          <button class="btn btn-secondary" onclick="showToast('Suhbat taklifi yuborildi!')" style="font-size: 12px; padding: 6px 16px; border-radius: 15px;">Suhbat belgilash</button>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (error) {
    container.innerHTML = `<p style="color: var(--danger-color)">Xatolik: ${error.message}</p>`;
  }
}

// YANGI ISH E'LONI JOYLASH (VAKANSIYA)
async function submitVacancy() {
  if (!state.token) {
    return showToast("E'lon berish uchun tizimga kiring!", "error");
  }

  const client_name = document.getElementById("vac-client").value.trim();
  const phone = document.getElementById("vac-phone").value.trim();
  const telegram_username = document.getElementById("vac-tg").value.trim();
  const description = document.getElementById("vac-desc").value.trim();
  const price = document.getElementById("vac-price").value.trim();
  
  // Yangi checkbox va dropdown filtr qiymatlari
  const format = document.getElementById("vac-format").value;
  const gender = document.getElementById("vac-gender").value;
  const noExp = document.getElementById("vac-tag-no-exp").checked ? "Tajribasiz" : "";
  const student = document.getElementById("vac-tag-student").checked ? "Talaba" : "";
  const shift = document.getElementById("vac-tag-shift").checked ? "Smenali" : "";

  if (!phone || !description) {
    return showToast("Telefon va Ish tavsifini yozish majburiy!", "error");
  }

  // Teglarni description oxiriga yashirin qilib qo'shamiz (bazani o'zgartirmasdan)
  let finalDescription = description;
  let tagList = [];
  tagList.push(`Format: ${format}`);
  if (gender !== "Farqi yo'q") {
    tagList.push(`Jins: ${gender === "Ayollar uchun" ? "Ayol" : "Erkak"}`);
  }
  if (noExp) tagList.push("Tajribasiz");
  if (student) tagList.push("Talaba");
  if (shift) tagList.push("Smenali");
  
  if (tagList.length > 0) {
    finalDescription += `\n#tags: [${tagList.join(", ")}]`;
  }

  try {
    await apiRequest("freelance/vacancies", "POST", { client_name, phone, telegram_username, description: finalDescription, price });
    showToast("Ish e'loningiz muvaffaqiyatli joylashtirildi!");
    
    // Formani tozalaymiz
    document.getElementById("vac-client").value = "";
    document.getElementById("vac-phone").value = "";
    document.getElementById("vac-tg").value = "";
    document.getElementById("vac-desc").value = "";
    document.getElementById("vac-price").value = "";
    document.getElementById("vac-format").value = "Online";
    document.getElementById("vac-gender").value = "Farqi yo'q";
    document.getElementById("vac-tag-no-exp").checked = false;
    document.getElementById("vac-tag-student").checked = false;
    document.getElementById("vac-tag-shift").checked = false;
    
    closeModal("vacancy-modal");
    await loadVacancies();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// REZYUME YUKLASH (CV)
async function submitCV() {
  if (!state.token) {
    return showToast("CV yuklash uchun tizimga kiring!", "error");
  }

  const full_name = document.getElementById("cv-name").value.trim();
  const age = parseInt(document.getElementById("cv-age").value);
  const phone = document.getElementById("cv-phone").value.trim();
  const telegram_username = document.getElementById("cv-tg").value.trim();
  const specialty = document.getElementById("cv-specialty").value.trim();
  const expected_salary = document.getElementById("cv-salary").value.trim();
  const experience = document.getElementById("cv-exp-select").value;
  const previous_work = document.getElementById("cv-prev-work").value.trim();

  // Yangi checkbox va dropdown filtr qiymatlari
  const gender = document.getElementById("cv-gender").value;
  const student = document.getElementById("cv-tag-student").checked ? "Talaba" : "";
  const shift = document.getElementById("cv-tag-shift").checked ? "Smenali" : "";

  if (!full_name || !age || !phone || !specialty || !expected_salary) {
    return showToast("Iltimos, rezyumening muhim maydonlarini to'ldiring!", "error");
  }

  // Teglarni previous_work oxiriga qo'shish
  let finalPrevWork = previous_work;
  let tagList = [];
  tagList.push(`Jins: ${gender === "Ayol" ? "Ayol" : "Erkak"}`);
  if (student) tagList.push("Talaba");
  if (shift) tagList.push("Smenali");
  
  finalPrevWork += `\n#tags: [${tagList.join(", ")}]`;

  try {
    await apiRequest("freelance/cv", "POST", { full_name, age, phone, telegram_username, specialty, expected_salary, experience, previous_work: finalPrevWork });
    showToast("Rezyumengiz saqlandi va Freelancer roliga o'tdingiz!");
    
    // Modal tozalash
    document.getElementById("cv-name").value = "";
    document.getElementById("cv-age").value = "";
    document.getElementById("cv-phone").value = "";
    document.getElementById("cv-tg").value = "";
    document.getElementById("cv-specialty").value = "";
    document.getElementById("cv-salary").value = "";
    document.getElementById("cv-prev-work").value = "";
    document.getElementById("cv-gender").value = "Ayol";
    document.getElementById("cv-tag-student").checked = false;
    document.getElementById("cv-tag-shift").checked = false;
    
    closeModal("cv-modal");
    await fetchUserProfile();
    await loadCVs();
  } catch (error) {
    showToast(error.message, "error");
  }
}


// PROFIL VIEW YUKLANISHI VA RENDER QILINISHI
async function loadProfileData() {
  if (!state.user) return;

  document.getElementById("profile-name").innerText = state.user.full_name;
  document.getElementById("profile-roles").innerText = "Rollar: " + (state.user.roles || []).join(", ");
  document.getElementById("profile-phone").innerText = "📞 Telefon: " + (state.user.phone || "kiritilmagan");
  document.getElementById("profile-email").innerText = "✉ Email: " + (state.user.email || "kiritilmagan");
  document.getElementById("profile-created").innerText = "A'zolik sanasi: " + new Date(state.user.created_at).toLocaleDateString();

  document.getElementById("edit-profile-name").value = state.user.full_name || "";
  document.getElementById("edit-profile-username").value = state.user.username || "";
  document.getElementById("edit-profile-phone").value = state.user.phone || "";
  document.getElementById("edit-profile-email").value = state.user.email || "";
  document.getElementById("edit-profile-password").value = "";

  // Rolga qarab tugmalarni boshqarish
  const teacherBtn = document.getElementById("btn-upgrade-teacher");
  const freelancerBtn = document.getElementById("btn-upgrade-freelancer");

  if (state.user.roles.includes("teacher")) {
    teacherBtn.style.display = "none";
    document.getElementById("my-created-courses-block").style.display = "block";
    await loadMyCreatedCourses();
  } else {
    teacherBtn.style.display = "block";
    document.getElementById("my-created-courses-block").style.display = "none";
  }

  if (state.user.roles.includes("freelancer")) {
    freelancerBtn.style.display = "none";
  } else {
    freelancerBtn.style.display = "block";
  }

  await loadMyPurchasedCourses();
}

// SOTIB OLINGAN KURS LARNI YUKLASH
async function loadMyPurchasedCourses() {
  const grid = document.getElementById("my-purchased-courses-grid");
  grid.innerHTML = "Yuklanmoqda...";

  try {
    const list = await apiRequest("purchases/my");
    grid.innerHTML = "";
    
    if (list.length === 0) {
      grid.innerHTML = "<p>Siz hali kurs sotib olmagansiz.</p>";
      return;
    }

    // Barcha xarid qilingan kurslarning detail ma'lumotlarini olamiz
    for (const p of list) {
      try {
        const c = await apiRequest(`courses/${p.course_id}`);
        const card = document.createElement("div");
        card.className = "course-card";
        card.innerHTML = `
          <div>
            <h4 class="card-title" style="margin-right:0px;">${c.title}</h4>
            <p class="card-desc" style="font-size:12px; margin-top:8px;">Sotib olingan: ${new Date(p.purchase_date).toLocaleDateString()}</p>
          </div>
          <button class="btn btn-secondary" onclick="viewCourseDetail(${c.id})" style="margin-top:15px; width:100%;">Darslarni boshlash →</button>
        `;
        grid.appendChild(card);
      } catch (e) {
        console.error(e);
      }
    }
  } catch (error) {
    grid.innerHTML = "<p>Yuklash xatosi.</p>";
  }
}

// O'QITUVCHI YARATGAN KURSLARNI YUKLASH
async function loadMyCreatedCourses() {
  const grid = document.getElementById("my-created-courses-grid");
  grid.innerHTML = "Yuklanmoqda...";

  try {
    const allCourses = await apiRequest("courses?my_only=true");
    grid.innerHTML = "";

    // O'qituvchiga tegishli kurslarni saralaymiz
    // Buning uchun teacher_profile.id ni bilish kerak
    const teacherId = state.user.teacher_profile?.id;
    const myCourses = allCourses.filter(c => c.teacher_id === teacherId);

    if (myCourses.length === 0) {
      grid.innerHTML = "<p>Siz hali kurs yaratmagansiz.</p>";
      return;
    }

    myCourses.forEach(c => {
      const card = document.createElement("div");
      card.className = "course-card";
      
      const locked_v = c.videos.filter(v => v.is_locked).length;
      const open_v = c.videos.filter(v => !v.is_locked).length;

      card.innerHTML = `
        <span class="card-tag" style="background: ${c.status ? 'var(--success-color)' : 'var(--danger-color)'}; color:#fff;">
          ${c.status ? 'Faol' : 'Nofaol'}
        </span>
        <div>
          <h4 class="card-title" style="margin-top:10px;">${c.title}</h4>
          <p style="font-size:12px; color:var(--text-secondary); margin-top:5px;">
            Yopiq: ${locked_v} ta, Ochiq: ${open_v} ta video.
          </p>
        </div>
        <div style="margin-top: 15px; display:flex; flex-direction:column; gap:5px;">
          <button class="btn btn-secondary" onclick="openAddVideoModal(${c.id})" style="font-size:12px; padding:6px;">+ Video qo'shish</button>
          ${!c.status ? `<button class="btn btn-primary" onclick="activateCourse(${c.id})" style="font-size:12px; padding:6px;">Kursni faollashtirish</button>` : ''}
        </div>
      `;
      grid.appendChild(card);
    });
  } catch (error) {
    grid.innerHTML = "<p>Kurslarni yuklashda xatolik.</p>";
  }
}

// PROFIL TAHRIRLASH
async function updateProfile() {
  const full_name = document.getElementById("edit-profile-name").value.trim();
  const username = document.getElementById("edit-profile-username").value.trim();
  const phone = document.getElementById("edit-profile-phone").value.trim();
  const email = document.getElementById("edit-profile-email").value.trim();
  const password = document.getElementById("edit-profile-password").value.trim();

  if (!full_name) return showToast("Ism bo'sh bo'lishi mumkin emas!", "error");
  if (!username) return showToast("Foydalanuvchi nomi bo'sh bo'lishi mumkin emas!", "error");

  const body = {
    full_name,
    username,
    phone: phone || null,
    email: email || null
  };

  if (password) {
    if (password.length < 6) return showToast("Parol kamida 6 ta belgidan iborat bo'lishi kerak!", "error");
    body.password = password;
  }

  try {
    const res = await apiRequest("users/me", "PUT", body);
    
    // Agar username o'zgarib tokenlar yangilangan bo'lsa, ularni saqlaymiz
    if (res.access_token) {
      localStorage.setItem("token", res.access_token);
      state.token = res.access_token;
    }
    
    showToast("Profil ma'lumotlari muvaffaqiyatli yangilandi!");
    await fetchUserProfile();
    await loadProfileData();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// O'QITUVCHILIK ROLIGA O'TISH
async function submitUpgradeTeacher() {
  const age = parseInt(document.getElementById("upgrade-age").value);
  const specialty = document.getElementById("upgrade-specialty").value.trim();
  const experience_years = parseInt(document.getElementById("upgrade-exp").value);
  const phone = document.getElementById("upgrade-phone").value.trim();
  const address = document.getElementById("upgrade-address").value.trim();
  const telegram_username = document.getElementById("upgrade-tg").value.trim();
  const bio = document.getElementById("upgrade-bio").value.trim();

  if (!age || !specialty || !phone || !address) {
    return showToast("Majburiy maydonlarni to'ldiring!", "error");
  }

  try {
    await apiRequest("users/me/upgrade-teacher", "POST", { age, specialty, experience_years, phone, address, telegram_username, bio });
    showToast("Tabriklaymiz! Endi siz o'qituvchisiz. Kurs yarata olasiz.");
    closeModal("upgrade-teacher-modal");
    await fetchUserProfile();
    await loadProfileData();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// FREELANCER ROLIGA KO'TARILISH (ODDIY TUGMA ORQALI)
async function upgradeToFreelancer() {
  try {
    await apiRequest("users/me/upgrade-freelancer", "POST");
    showToast("Sizga freelancer roli berildi!");
    await fetchUserProfile();
    await loadProfileData();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// YANGI KURS YARATISH (O'QITUVCHI)
async function submitCreateCourse() {
  const title = document.getElementById("course-title").value.trim();
  const price = parseFloat(document.getElementById("course-price").value);
  const descText = document.getElementById("course-desc-text").value.trim();

  if (!title || isNaN(price) || !descText) {
    return showToast("Barcha maydonlarni to'ldiring!", "error");
  }

  try {
    // Soddalik uchun description maydonini bitta bo'lim shaklida yuboramiz
    const description = { "Tavsif": descText };
    await apiRequest("courses", "POST", { title, price, description });
    showToast("Kurs yaratildi! Uni faollashtirish uchun videolar yuklang.");
    closeModal("add-course-modal");
    await loadMyCreatedCourses();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// VIDEO QO'SHISH MODALINI OCHISH
function openAddVideoModal(courseId) {
  document.getElementById("add-video-course-id").value = courseId;
  openModal("add-video-modal");
}

// VIDEO KIRITISH TURINI O'ZGARTIRISH
function toggleVideoInputType(value) {
  if (value === "link") {
    document.getElementById("video-link-group").style.display = "block";
    document.getElementById("video-file-group").style.display = "none";
  } else {
    document.getElementById("video-link-group").style.display = "none";
    document.getElementById("video-file-group").style.display = "block";
  }
}

// VIDEO DARSNI SAQLASH (Google Drive integratsiyasi bilan)
async function submitAddVideo() {
  const courseId = document.getElementById("add-video-course-id").value;
  const title = document.getElementById("video-title").value.trim();
  const order = parseInt(document.getElementById("video-order").value) || 1;
  const is_locked = document.getElementById("video-locked").value === "true";
  const inputType = document.getElementById("video-input-type").value;

  if (!title) {
    return showToast("Dars sarlavhasi talab qilinadi!", "error");
  }

  try {
    if (inputType === "link") {
      const rawLink = document.getElementById("video-drive-link").value.trim();
      if (!rawLink) {
        return showToast("Google Drive havolasi kiritilishi shart!", "error");
      }
      const google_drive_link = normalizeVideoUrl(rawLink).src;
      await apiRequest(`courses/${courseId}/videos`, "POST", { title, google_drive_link, is_locked, order, price: 0.0 });
      showToast("Video havola kursga muvaffaqiyatli qo'shildi!");
    } else {
      const fileInput = document.getElementById("video-file-input");
      if (!fileInput.files || fileInput.files.length === 0) {
        return showToast("Iltimos, video faylni tanlang!", "error");
      }
      
      showToast("Video Google Drive-ga yuklanmoqda... Terminalni kuzating.", "info");

      const formData = new FormData();
      formData.append("title", title);
      formData.append("order", order);
      formData.append("is_locked", is_locked);
      formData.append("file", fileInput.files[0]);

      const headers = {};
      if (state.token) {
        headers["Authorization"] = "Bearer " + state.token;
      }

      const res = await fetch(`api/courses/${courseId}/videos/upload`, {
        method: "POST",
        headers: headers,
        body: formData
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Video yuklashda xatolik yuz berdi.");
      }

      showToast("Video muvaffaqiyatli yuklandi va Google Drive-ga saqlandi!");
    }

    closeModal("add-video-modal");
    
    // Modal inputlarini tozalash
    document.getElementById("video-title").value = "";
    document.getElementById("video-drive-link").value = "";
    document.getElementById("video-file-input").value = "";
    document.getElementById("video-input-type").value = "link";
    toggleVideoInputType("link");

    await loadMyCreatedCourses();
  } catch (error) {
    showToast(error.message, "error");
  }
}


// KURSNI FAOLLASHTIRISH (status = true qilish)
async function activateCourse(courseId) {
  try {
    await apiRequest(`courses/${courseId}`, "PUT", { status: true });
    showToast("Kurs muvaffaqiyatli faollashtirildi va saytga joylandi!");
    await loadMyCreatedCourses();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// SUPERADMIN DASHBOARD MA'LUMOTLARINI YUKLASH
async function loadAdminDashboard() {
  const statsContainer = document.getElementById("admin-stats-container");
  const salesTable = document.getElementById("admin-sales-table-body");
  const usersTable = document.getElementById("admin-users-table-body");

  statsContainer.innerHTML = "Statistikalar yuklanmoqda...";
  salesTable.innerHTML = "<tr><td colspan='7'>Sotuvlar yuklanmoqda...</td></tr>";
  usersTable.innerHTML = "<tr><td colspan='7'>Foydalanuvchilar yuklanmoqda...</td></tr>";

  try {
    // 1. Keshdagi statistikani yuklash
    const stats = await apiRequest("admin/stats");
    statsContainer.innerHTML = `
      <div class="stats-card">
        <h3>${stats.total_users}</h3>
        <p>Jami a'zolar</p>
      </div>
      <div class="stats-card">
        <h3>${stats.active_users}</h3>
        <p>Faol a'zolar</p>
      </div>
      <div class="stats-card">
        <h3>${stats.total_teachers}</h3>
        <p>O'qituvchilar</p>
      </div>
      <div class="stats-card">
        <h3>${stats.sold_courses} ta</h3>
        <p>Sotilgan Kurslar</p>
      </div>
    `;

    // 2. Sotuvlar tarixini yuklash
    const sales = await apiRequest("admin/sales");
    salesTable.innerHTML = "";
    if (sales.length === 0) {
      salesTable.innerHTML = "<tr><td colspan='7'>Sotuvlar tarixi bo'sh.</td></tr>";
    } else {
      sales.forEach(s => {
        salesTable.innerHTML += `
          <tr>
            <td>${s.purchase_id}</td>
            <td>${s.user_name}</td>
            <td>${s.user_phone}</td>
            <td>${s.course_title}</td>
            <td>${s.price.toLocaleString()} UZS</td>
            <td>${new Date(s.date).toLocaleString()}</td>
            <td style="color: var(--success-color); font-weight:bold;">${s.status.toUpperCase()}</td>
          </tr>
        `;
      });
    }

    // 3. Foydalanuvchilar ro'yxati
    const users = await apiRequest("admin/users");
    usersTable.innerHTML = "";
    users.forEach(u => {
      usersTable.innerHTML += `
        <tr>
          <td>${u.id}</td>
          <td>${u.full_name}</td>
          <td>${u.phone}</td>
          <td>${u.email || '-'}</td>
          <td>${u.roles.join(", ")}</td>
          <td>
            <span style="color: ${u.is_active ? 'var(--success-color)' : 'var(--danger-color)'}">
              ${u.is_active ? 'Faol' : 'Bloklangan'}
            </span>
          </td>
          <td>
            <button class="btn btn-secondary" onclick="toggleUserStatus(${u.id}, ${u.is_active})" style="padding: 4px 8px; font-size:11px;">
              ${u.is_active ? 'Bloklash' : 'Aktiv qilish'}
            </button>
            <button class="btn btn-secondary" onclick="deleteUserByAdmin(${u.id})" style="padding: 4px 8px; font-size:11px; background: var(--danger-color); color:#fff; border:none;">
              O'chirish
            </button>
          </td>
        </tr>
      `;
    });

  } catch (error) {
    showToast("Dashboard yuklashda xatolik: " + error.message, "error");
  }
}

// ADMIN TOMONIDAN USER STATUSINI O'ZGARTIRISH
async function toggleUserStatus(userId, currentStatus) {
  try {
    await apiRequest(`admin/users/${userId}`, "PUT", {}, false); // Bu yerda URL parametrlar orqali boshqariladi
    // Dynamic query parameter bilan PUT qilamiz
    await fetch(`${API_URL}/api/admin/users/${userId}?is_active=${!currentStatus}`, {
      method: "PUT",
      headers: {
        "Authorization": `Bearer ${state.token}`,
        "Content-Type": "application/json"
      }
    });
    showToast("Foydalanuvchi holati yangilandi!");
    await loadAdminDashboard();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// ADMIN TOMONIDAN USERNI BUTUNLAY O'CHIRISH
async function deleteUserByAdmin(userId) {
  if (!confirm("Foydalanuvchini butunlay o'chirishga rozimisiz? Barcha xaridlar va ma'lumotlar o'chadi.")) return;

  try {
    await apiRequest(`admin/users/${userId}`, "DELETE");
    showToast("Foydalanuvchi muvaffaqiyatli o'chirildi!");
    await loadAdminDashboard();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// ADMIN KESHINI MAJBURIY TOZALASH
async function forceClearCache() {
  try {
    await apiRequest("admin/stats/clear-cache", "POST");
    showToast("Redis statistika keshi tozalandi!");
    await loadAdminDashboard();
  } catch (error) {
    showToast(error.message, "error");
  }
}

// AMOCRM BOG'LASH (SUPERADMIN)
async function authorizeAmoCRM() {
  try {
    const data = await apiRequest("amocrm/authorize");
    if (data.authorize_url) {
      window.location.href = data.authorize_url;
    } else if (data.mock_auth_url) {
      showToast(data.message);
      setTimeout(() => {
        window.location.href = data.mock_auth_url;
      }, 1500);
    }
  } catch (error) {
    showToast(error.message, "error");
  }
}

// URL-DAGI CALLBACKNI TEKSHIRISH
function checkAmoCRMCallback() {
  const urlParams = new URLSearchParams(window.location.search);
  const code = urlParams.get("code");
  if (code) {
    // URL-dagi code-ni olib callback endpointga yuboramiz
    showToast("AmoCRM bog'lanmoqda...");
    apiRequest(`amocrm/callback?code=${code}`)
      .then(res => {
        showToast(res.message);
        // Parametrlarni URL-dan tozalaymiz
        window.history.replaceState({}, document.title, window.location.pathname);
        switchView("admin");
      })
      .catch(err => {
        showToast(err.message, "error");
      });
  }
}

// YAGONA SOZLAMALAR MENYUSINI OCHISH / YOPISH
function toggleSettingsMenu(event) {
  event.stopPropagation();
  const dropdown = document.getElementById("settingsDropdownMenu");
  if (dropdown) {
    if (dropdown.style.display === "block") {
      dropdown.style.display = "none";
    } else {
      dropdown.style.display = "block";
    }
  }
}

// Tashqariga bosilganda sozlamalar oynasini yopish
document.addEventListener("click", (event) => {
  const dropdown = document.getElementById("settingsDropdownMenu");
  const wrapper = document.querySelector(".settings-menu-wrapper");
  if (dropdown && wrapper && !wrapper.contains(event.target)) {
    dropdown.style.display = "none";
  }
});
