// Renders the account area of the navbar (Sign in vs. name + logout + admin link)
// and highlights the current page's nav link.
function renderNav() {
  const account = document.getElementById("nav-account");
  if (!account) return;
  const user = getUser();

  if (!user) {
    account.innerHTML = `<a href="login.html" class="nav-link">Sign in</a>`;
    return;
  }

  const adminLink = user.role === "admin"
    ? `<a href="admin.html" class="nav-link">Admin</a>`
    : "";

  account.innerHTML = `
    ${adminLink}
    <a href="orders.html" class="nav-link">Orders</a>
    <span class="text-sm text-stone-500">Hi, ${user.name.split(" ")[0]}</span>
    <button id="logout-btn" class="nav-link">Log out</button>
  `;

  document.getElementById("logout-btn").addEventListener("click", () => {
    clearToken();
    window.location.href = "index.html";
  });
}

document.addEventListener("DOMContentLoaded", () => {
  renderNav();
  refreshCartBadge();
});
