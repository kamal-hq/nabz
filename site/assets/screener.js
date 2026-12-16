(function () {
  "use strict";

  var tbody = document.getElementById("screener-tbody");
  var searchEl = document.getElementById("screener-search");
  var sectorEl = document.getElementById("screener-sector");
  var bandEl = document.getElementById("screener-band");
  var sortEl = document.getElementById("screener-sort");
  if (!tbody) return;

  var rowsData = [];

  function fmtNum(val) {
    if (val === null || val === undefined) return "N/A";
    return Number(val).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function renderTable() {
    var q = (searchEl.value || "").trim().toLowerCase();
    var sec = sectorEl.value;
    var band = bandEl.value;
    var sortParts = (sortEl.value || "symbol:asc").split(":");
    var sortKey = sortParts[0];
    var sortDir = sortParts[1] === "desc" ? -1 : 1;

    var filtered = rowsData.filter(function (r) {
      if (q && r.symbol.toLowerCase().indexOf(q) === -1 && r.name.toLowerCase().indexOf(q) === -1) {
        return false;
      }
      if (sec && r.sector !== sec) return false;
      if (band && r.band !== band) return false;
      return true;
    });

    filtered.sort(function (a, b) {
      var av = a[sortKey];
      var bv = b[sortKey];
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      if (typeof av === "string") return av.localeCompare(bv) * sortDir;
      return (av - bv) * sortDir;
    });

    tbody.innerHTML = "";
    if (!filtered.length) {
      var emptyTr = document.createElement("tr");
      var emptyTd = document.createElement("td");
      emptyTd.colSpan = 7;
      emptyTd.textContent = "No matching companies.";
      emptyTr.appendChild(emptyTd);
      tbody.appendChild(emptyTr);
      return;
    }

    filtered.forEach(function (r) {
      var tr = document.createElement("tr");

      var tdSym = document.createElement("td");
      var link = document.createElement("a");
      link.href = "../companies/" + encodeURIComponent(r.symbol) + "/index.html";
      link.className = "mono";
      link.textContent = r.symbol;
      tdSym.appendChild(link);

      var tdName = document.createElement("td");
      tdName.textContent = r.name;

      var tdSec = document.createElement("td");
      tdSec.textContent = r.sector;

      var tdClose = document.createElement("td");
      tdClose.className = "mono";
      tdClose.textContent = fmtNum(r.latest_close);

      var tdTrend = document.createElement("td");
      tdTrend.className = "mono";
      tdTrend.textContent = fmtNum(r.trend_score);

      var tdTotal = document.createElement("td");
      tdTotal.className = "mono";
      tdTotal.textContent = fmtNum(r.total_score);

      var tdBand = document.createElement("td");
      var badge = document.createElement("span");
      badge.className = "badge " + r.badge_class;
      badge.textContent = r.badge_icon + " " + r.band;
      tdBand.appendChild(badge);

      tr.appendChild(tdSym);
      tr.appendChild(tdName);
      tr.appendChild(tdSec);
      tr.appendChild(tdClose);
      tr.appendChild(tdTrend);
      tr.appendChild(tdTotal);
      tr.appendChild(tdBand);
      tbody.appendChild(tr);
    });
  }

  fetch("../data/screener.json")
    .then(function (resp) { return resp.json(); })
    .then(function (data) {
      rowsData = data.companies || [];
      var sectors = Array.from(new Set(rowsData.map(function (r) { return r.sector; }))).sort();
      var bands = Array.from(new Set(rowsData.map(function (r) { return r.band; }))).sort();
      sectors.forEach(function (s) {
        var opt = document.createElement("option");
        opt.value = s;
        opt.textContent = s;
        sectorEl.appendChild(opt);
      });
      bands.forEach(function (b) {
        var opt = document.createElement("option");
        opt.value = b;
        opt.textContent = b;
        bandEl.appendChild(opt);
      });
      renderTable();
    })
    .catch(function () {
      tbody.innerHTML = "<tr><td colspan='7'>Unable to load screener data.</td></tr>";
    });

  [searchEl, sectorEl, bandEl, sortEl].forEach(function (el) {
    if (el) el.addEventListener("input", renderTable);
    if (el) el.addEventListener("change", renderTable);
  });
})();
