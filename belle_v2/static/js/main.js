function confirmDelete(formId) {
  if (confirm('Are you sure? This cannot be undone.')) document.getElementById(formId).submit();
}
document.addEventListener('DOMContentLoaded', function() {
  setTimeout(() => document.querySelectorAll('.alert').forEach(el => { try { new bootstrap.Alert(el).close(); } catch(e){} }), 4000);
  const phoneInput = document.getElementById('phoneInput');
  if (phoneInput) {
    phoneInput.addEventListener('blur', async function() {
      const phone = this.value.trim();
      if (phone.length >= 10) {
        const res = await fetch('/api/customer_lookup?phone=' + phone);
        const data = await res.json();
        if (data.found) {
          const n = document.getElementById('clientName'); const e = document.getElementById('clientEmail');
          if (n) n.value = data.name; if (e) e.value = data.email;
          showToast('Customer found: ' + data.name);
        }
      }
    });
  }
});
function showToast(msg) {
  const el = document.createElement('div');
  el.className = 'position-fixed bottom-0 end-0 m-3'; el.style.zIndex = 9999;
  el.innerHTML = '<div class="toast show align-items-center text-bg-success border-0" style="border-radius:12px;"><div class="d-flex"><div class="toast-body"><i class="bi bi-check-circle-fill me-2"></i>' + msg + '</div><button class="btn-close btn-close-white me-2 m-auto" onclick="this.closest(\'.position-fixed\').remove()"></button></div></div>';
  document.body.appendChild(el); setTimeout(() => el.remove(), 3000);
}
