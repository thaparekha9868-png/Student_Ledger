// Auto-fade flash messages after a few seconds
document.querySelectorAll('.flash').forEach((el) => {
  setTimeout(() => {
    el.style.transition = 'opacity .5s ease';
    el.style.opacity = '0';
  }, 4000);
});

// Subtle "stamped" confirmation on the grade-entry save button
document.querySelectorAll('.stamp-on-submit').forEach((btn) => {
  btn.closest('form').addEventListener('submit', () => {
    btn.textContent = 'Stamping ledger…';
    btn.disabled = true;
  });
});
