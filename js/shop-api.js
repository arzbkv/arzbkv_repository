/* @arzbkv shop — browser-side shop logic and API requests */
const API_BASE = ""; // Same-origin: server.py serves the website and API.

const state = { products: [], category: "All", search: "", cart: loadCart() };
const $ = (selector) => document.querySelector(selector);
const money = (amount) => `$${Number(amount).toFixed(2)}`;

function loadCart() {
  try { return JSON.parse(localStorage.getItem("arzbkv-cart") || "[]"); }
  catch { return []; }
}
function saveCart() {
  localStorage.setItem("arzbkv-cart", JSON.stringify(state.cart));
  renderCart();
}
async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
}
function showToast(message) {
  const toast = $("#toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 2200);
}
function productCard(product) {
  return `<article class="product-card">
    <div class="product-visual">
      <span class="product-tag">${escapeHTML(product.tag || "ESSENTIAL")}</span>
      <img src="${escapeHTML(product.image_url)}" alt="${escapeHTML(product.name)}" loading="lazy">
      <button class="quick-add" type="button" data-add="${product.id}" aria-label="Add ${escapeHTML(product.name)} to bag">+</button>
    </div>
    <div class="product-info"><div><p class="product-name">${escapeHTML(product.name)}</p><p class="product-category">${escapeHTML(product.category)}</p></div><span class="product-price">${money(product.price)}</span></div>
  </article>`;
}
function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[char]));
}
function renderProducts() {
  const grid = $("#product-grid");
  if (!grid) return;
  const filtered = state.products.filter((product) => {
    const matchesCategory = state.category === "All" || product.category === state.category;
    const term = state.search.toLowerCase();
    return matchesCategory && `${product.name} ${product.category} ${product.description}`.toLowerCase().includes(term);
  });
  grid.innerHTML = filtered.length ? filtered.map(productCard).join("") : '<div class="empty-state">No products found. Try another search.</div>';
  $("#catalog-note").textContent = `Showing ${filtered.length} of ${state.products.length} products`;
}
function addToCart(id) {
  const product = state.products.find((item) => item.id === Number(id));
  if (!product) return;
  const existing = state.cart.find((item) => item.product_id === product.id);
  if (existing) existing.quantity += 1;
  else state.cart.push({ product_id: product.id, name: product.name, price: Number(product.price), quantity: 1 });
  saveCart();
  showToast(`${product.name} added to your bag`);
}
function changeQuantity(id, change) {
  const item = state.cart.find((entry) => entry.product_id === Number(id));
  if (!item) return;
  item.quantity += change;
  if (item.quantity <= 0) state.cart = state.cart.filter((entry) => entry.product_id !== Number(id));
  saveCart();
}
function renderCart() {
  const count = state.cart.reduce((sum, item) => sum + item.quantity, 0);
  if ($("#cart-count")) $("#cart-count").textContent = count;
  if (!$("#cart-items")) return;
  $("#cart-items").innerHTML = state.cart.length ? state.cart.map((item) => `
    <div class="cart-row"><div><strong>${escapeHTML(item.name)}</strong><small>${money(item.price)} each</small>
      <div class="quantity-controls"><button type="button" data-quantity="${item.product_id}" data-change="-1" aria-label="Decrease quantity">−</button><span>${item.quantity}</span><button type="button" data-quantity="${item.product_id}" data-change="1" aria-label="Increase quantity">+</button></div>
    </div><span class="cart-line-price">${money(item.price * item.quantity)}</span></div>`).join("") : '<p class="empty-cart">Your bag is waiting for something good.</p>';
  $("#cart-subtotal").textContent = money(state.cart.reduce((sum, item) => sum + item.price * item.quantity, 0));
}
function toggleCart(open) {
  $("#cart-drawer").classList.toggle("open", open);
  $("#cart-drawer").setAttribute("aria-hidden", String(!open));
  $("#cart-overlay").hidden = !open;
  document.body.style.overflow = open ? "hidden" : "";
}
async function checkout() {
  const message = $("#checkout-message");
  if (!state.cart.length) { message.textContent = "Add an item to your bag first."; return; }
  const savedUser = localStorage.getItem("arzbkv-user");
  if (!savedUser) {
    message.textContent = "Please create an account before placing an order.";
    window.setTimeout(() => { window.location.href = "register.html"; }, 1000);
    return;
  }
  try {
    const user = JSON.parse(savedUser);
    const result = await apiRequest("/api/orders", {
      method: "POST",
      body: JSON.stringify({ user_id: user.id, items: state.cart.map(({ product_id, quantity }) => ({ product_id, quantity })) })
    });
    state.cart = [];
    saveCart();
    message.textContent = `Order #${result.order_ids.join(", ")} placed successfully. Thank you!`;
  } catch (error) { message.textContent = error.message; }
}
async function initShop() {
  if (!$("#product-grid")) return;
  try {
    const result = await apiRequest("/api/products");
    state.products = result.products;
    renderProducts();
  } catch (error) {
    $("#product-grid").innerHTML = `<div class="empty-state">The shop could not load products. Start the server with <strong>python3 server.py</strong>, then refresh.</div>`;
    console.error(error);
  }
  renderCart();
  $("#category-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-category]");
    if (!button) return;
    state.category = button.dataset.category;
    document.querySelectorAll(".filter-chip").forEach((chip) => chip.classList.toggle("active", chip === button));
    renderProducts();
  });
  $("#product-search").addEventListener("input", (event) => { state.search = event.target.value.trim(); renderProducts(); });
  $("#product-grid").addEventListener("click", (event) => {
    const button = event.target.closest("[data-add]");
    if (button) addToCart(button.dataset.add);
  });
  $("#cart-items").addEventListener("click", (event) => {
    const button = event.target.closest("[data-quantity]");
    if (button) changeQuantity(button.dataset.quantity, Number(button.dataset.change));
  });
  $("#cart-toggle").addEventListener("click", () => toggleCart(true));
  $("#cart-close").addEventListener("click", () => toggleCart(false));
  $("#cart-overlay").addEventListener("click", () => toggleCart(false));
  $("#checkout-button").addEventListener("click", checkout);
}
async function initRegistration() {
  const form = $("#register-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = $("#register-message");
    const submit = $("#register-submit");
    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());
    submit.disabled = true;
    message.textContent = "Creating your account...";
    try {
      const result = await apiRequest("/api/register", { method: "POST", body: JSON.stringify(payload) });
      localStorage.setItem("arzbkv-user", JSON.stringify(result.user));
      message.textContent = `Welcome, ${result.user.name}! Your account is ready.`;
      form.reset();
      window.setTimeout(() => { window.location.href = "index.html"; }, 1300);
    } catch (error) { message.textContent = error.message; }
    finally { submit.disabled = false; }
  });
}
document.addEventListener("DOMContentLoaded", () => { initShop(); initRegistration(); });
