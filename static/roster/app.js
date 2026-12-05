(() => {
  const status = document.getElementById("sync-status");
  const updated = document.getElementById("last-updated");
  const list = document.getElementById("live-shifts");
  if (!window.VC_LIVE_URL || !list) return;
  let failures = 0;
  const refresh = async () => {
    try {
      const response = await fetch(window.VC_LIVE_URL, {headers: {"X-Requested-With":"XMLHttpRequest"}, credentials:"same-origin"});
      if (!response.ok) throw new Error("Live request failed");
      const data = await response.json();
      failures = 0;
      if (status) status.textContent = "Live · all changes synced";
      if (updated) updated.textContent = "Last checked " + new Date(data.server_time).toLocaleTimeString();
      data.shifts.forEach(item => {
        const card = list.querySelector(`[data-shift-id="${item.id}"]`);
        if (card) {
          const vacancy = card.querySelector(".vacancy-value");
          if (vacancy && vacancy.textContent !== String(item.vacancies)) {
            vacancy.textContent = item.vacancies;
            vacancy.animate([{transform:"scale(1.25)",color:"#9ce7c1"},{transform:"scale(1)",color:""}],{duration:450,easing:"cubic-bezier(.2,1.6,.4,1)"});
          }
        }
      });
    } catch (e) {
      failures++;
      if (status) status.textContent = failures > 2 ? "Connection lost · showing possibly stale data" : "Reconnecting to live updates…";
    }
  };
  refresh();
  window.setInterval(refresh, 5000);
})();
