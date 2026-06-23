/* 
  LL(1) Parser - Main application script
  Orchestrates state, UI transitions, step-by-step playback, and API calls.
*/

document.addEventListener("DOMContentLoaded", () => {
  // --- State Variables ---
  let currentGrammar = "";
  let lastAnalyzedGrammar = "";
  let parseSteps = [];
  let currentStepIdx = 0;
  let autoPlayInterval = null;

  // --- Element Selection ---
  const loader = document.getElementById("loader");
  
  // Inputs
  const sampleSelect = document.getElementById("sample-select");
  const fileInput = document.getElementById("file-input");
  const fileUploadLabel = document.getElementById("file-upload-label");
  const fileUploadText = document.getElementById("file-upload-text");
  const grammarInput = document.getElementById("grammar-input");
  const stringInput = document.getElementById("string-input");
  
  // Buttons
  const analyzeBtn = document.getElementById("analyze-btn");
  const parseBtn = document.getElementById("parse-btn");
  
  // Status Boxes
  const grammarStatus = document.getElementById("grammar-status");
  const parseStatus = document.getElementById("parse-status");
  
  // Tabs & Panels
  const tabButtons = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");
  
  // View/Content Containers
  const setsEmpty = document.getElementById("sets-empty");
  const setsContent = document.getElementById("sets-content");
  const firstTableBody = document.querySelector("#first-table tbody");
  const followTableBody = document.querySelector("#follow-table tbody");
  const productionsDisplay = document.getElementById("productions-display");
  
  const tableEmpty = document.getElementById("table-empty");
  const tableContent = document.getElementById("table-content");
  const parseTableEl = document.getElementById("parse-table-el");
  const tableWarnings = document.getElementById("table-warnings");
  const ll1BadgeRow = document.getElementById("ll1-badge-row");
  
  const traceEmpty = document.getElementById("trace-empty");
  const traceContent = document.getElementById("trace-content");
  const traceTableBody = document.querySelector("#trace-table tbody");
  const traceBanner = document.getElementById("trace-result-banner");
  
  const treeEmpty = document.getElementById("tree-empty");
  const treeContent = document.getElementById("tree-content");

  // Stepper Elements
  const stepFirstBtn = document.getElementById("step-first");
  const stepPrevBtn = document.getElementById("step-prev");
  const stepNextBtn = document.getElementById("step-next");
  const stepLastBtn = document.getElementById("step-last");
  const stepAutoBtn = document.getElementById("step-auto");
  const stepCounter = document.getElementById("step-counter");

  // --- UI Utilities ---
  function showLoader() { loader.classList.remove("hidden"); }
  function hideLoader() { loader.classList.add("hidden"); }

  function showStatus(el, type, text) {
    el.className = `status-box status-${type}`;
    el.textContent = text;
    el.classList.remove("hidden");
  }

  function hideStatus(el) {
    el.classList.add("hidden");
  }

  // Tab switching
  tabButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      tabButtons.forEach(b => b.classList.remove("active"));
      tabPanels.forEach(p => p.classList.remove("active"));
      
      btn.classList.add("active");
      const targetPanel = document.getElementById(`tab-${btn.dataset.tab}`);
      if (targetPanel) targetPanel.classList.add("active");

      // Recalculate and re-center parse tree layout when the tab becomes visible
      if (btn.dataset.tab === "tree" && typeof renderParseTree === "function") {
        setTimeout(() => {
          renderParseTree();
        }, 50);
      }
    });
  });

  function switchTab(tabName) {
    const btn = document.querySelector(`.tab-btn[data-tab="${tabName}"]`);
    if (btn) btn.click();
  }

  // --- Grammar Loading ---
  sampleSelect.addEventListener("change", (e) => {
    if (e.target.value) {
      grammarInput.value = e.target.value;
      hideStatus(grammarStatus);
    }
  });

  fileInput.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;

    fileUploadText.textContent = `📄 ${file.name}`;
    const formData = new FormData();
    formData.append("file", file);

    showLoader();
    fetch("/api/upload", {
      method: "POST",
      body: formData
    })
    .then(r => r.json())
    .then(data => {
      hideLoader();
      if (data.error) {
        showStatus(grammarStatus, "error", data.error);
      } else {
        grammarInput.value = data.content;
        hideStatus(grammarStatus);
      }
    })
    .catch(err => {
      hideLoader();
      showStatus(grammarStatus, "error", "Network error uploading file.");
    });
  });

  // --- API: Analyze Grammar ---
  analyzeBtn.addEventListener("click", () => {
    currentGrammar = grammarInput.value.trim();
    if (!currentGrammar) {
      showStatus(grammarStatus, "error", "Please write or load a CFG first.");
      return;
    }

    showLoader();
    hideStatus(grammarStatus);
    
    fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ grammar: currentGrammar })
    })
    .then(r => r.json())
    .then(data => {
      hideLoader();
      if (data.error) {
        showStatus(grammarStatus, "error", data.error);
        parseBtn.disabled = true;
        return;
      }

      lastAnalyzedGrammar = currentGrammar;
      parseBtn.disabled = false;
      if (data.info) {
        showStatus(grammarStatus, "warn", data.info);
      } else {
        showStatus(grammarStatus, "success", "Grammar parsed and analyzed successfully!");
      }

      // Update FIRST/FOLLOW tables
      populateSetsTable(data);
      
      // Update Parse Table
      populateParseTable(data);

      // Reset parsing step screen
      resetParsingScreen();

      // Show FIRST/FOLLOW tab by default
      switchTab("sets");
    })
    .catch(err => {
      hideLoader();
      showStatus(grammarStatus, "error", "Failed to analyze grammar.");
    });
  });

  function populateSetsTable(data) {
    setsEmpty.classList.add("hidden");
    setsContent.classList.remove("hidden");

    firstTableBody.innerHTML = "";
    followTableBody.innerHTML = "";

    // FIRST
    data.non_terminals.forEach(nt => {
      const row = document.createElement("tr");
      const listStr = data.first[nt].map(s => `<span class="symbol-term">${s}</span>`).join(", ");
      row.innerHTML = `<td class="symbol-nt">${nt}</td><td>${listStr}</td>`;
      firstTableBody.appendChild(row);
    });

    // FOLLOW
    data.non_terminals.forEach(nt => {
      const row = document.createElement("tr");
      const listStr = data.follow[nt].map(s => `<span class="symbol-term">${s}</span>`).join(", ");
      row.innerHTML = `<td class="symbol-nt">${nt}</td><td>${listStr}</td>`;
      followTableBody.appendChild(row);
    });

    // CFG Productions list
    productionsDisplay.innerHTML = `<h3 class="sets-heading">Parsed CFG Rules</h3><div class="code-textarea" style="background:#0f172a; margin-top:0.5rem; padding:1rem; border-radius:8px;">` +
      Object.entries(data.productions).map(([nt, bodies]) => {
        return `<div><strong class="symbol-nt">${nt}</strong> &rarr; ${bodies.join(" | ")}</div>`;
      }).join("") + "</div>";
  }

  function populateParseTable(data) {
    tableEmpty.classList.add("hidden");
    tableContent.classList.remove("hidden");

    // Display Warnings / conflicts
    if (data.warnings && data.warnings.length > 0) {
      tableWarnings.innerHTML = `<strong>⚠️ Parsing Warnings / Conflicts detected:</strong><ul>` +
        data.warnings.map(w => `<li>${w}</li>`).join("") + `</ul>`;
      tableWarnings.classList.remove("hidden");
    } else {
      tableWarnings.classList.add("hidden");
    }

    // Display Badges
    ll1BadgeRow.innerHTML = "";
    const isLL1Badge = document.createElement("span");
    isLL1Badge.className = data.is_ll1 ? "badge badge-teal" : "badge badge-purple";
    isLL1Badge.textContent = data.is_ll1 ? "LL(1) Compliant" : "Not LL(1) / Conflicts Present";
    ll1BadgeRow.appendChild(isLL1Badge);

    // Build Table headers (Terminals + $)
    const terminals = data.terminals; // array includes $
    parseTableEl.innerHTML = "";
    
    const thead = document.createElement("thead");
    const trHead = document.createElement("tr");
    trHead.innerHTML = `<th>Non-Terminal</th>` + terminals.map(t => `<th>${t}</th>`).join("");
    thead.appendChild(trHead);
    parseTableEl.appendChild(thead);

    const tbody = document.createElement("tbody");
    data.non_terminals.forEach(nt => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td class="nt-label">${nt}</td>` + terminals.map(t => {
        const entry = data.parse_table[nt][t];
        if (entry) {
          if (entry.startsWith("CONFLICT:")) {
            return `<td class="cell-conflict">${entry}</td>`;
          }
          return `<td class="cell-entry">${entry}</td>`;
        }
        return `<td class="cell-error">—</td>`;
      }).join("");
      tbody.appendChild(tr);
    });
    parseTableEl.appendChild(tbody);
  }

  function resetParsingScreen() {
    traceEmpty.classList.remove("hidden");
    traceContent.classList.add("hidden");
    treeEmpty.classList.remove("hidden");
    treeContent.classList.add("hidden");
    hideStatus(parseStatus);
    stringInput.value = "";
    parseSteps = [];
    currentStepIdx = 0;
    stopAutoPlay();
  }

  // --- API: Parse String ---
  parseBtn.addEventListener("click", () => {
    const inputVal = stringInput.value.trim();
    if (!inputVal) {
      showStatus(parseStatus, "error", "Please enter input tokens to parse.");
      return;
    }

    showLoader();
    hideStatus(parseStatus);
    stopAutoPlay();

    fetch("/api/parse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        grammar: lastAnalyzedGrammar,
        input: inputVal
      })
    })
    .then(r => r.json())
    .then(data => {
      hideLoader();
      if (data.error) {
        showStatus(parseStatus, "error", data.error);
        return;
      }

      parseSteps = data.steps;
      currentStepIdx = 0;

      // Populate Steps Trace
      populateTraceTable(data);

      // Render Parse Tree if accepted
      if (data.accepted && data.tree) {
        treeEmpty.classList.add("hidden");
        treeContent.classList.remove("hidden");
        renderParseTree(data.tree);
      } else {
        treeEmpty.classList.remove("hidden");
        treeEmpty.innerHTML = `<div class="empty-icon">❌</div><p>No parse tree available because the input string was rejected.</p>`;
        treeContent.classList.add("hidden");
      }

      // Switch to Step Trace panel
      switchTab("trace");
    })
    .catch(err => {
      hideLoader();
      showStatus(parseStatus, "error", "Failed to perform string parsing.");
    });
  });

  function populateTraceTable(data) {
    traceEmpty.classList.add("hidden");
    traceContent.classList.remove("hidden");

    // Banner
    if (data.accepted) {
      traceBanner.className = "result-banner success";
      traceBanner.innerHTML = `✓ String Accepted successfully! Total Steps: ${parseSteps.length}`;
    } else {
      traceBanner.className = "result-banner error";
      traceBanner.innerHTML = `✗ String Rejected. Error: ${data.error_message}`;
    }

    traceTableBody.innerHTML = "";
    parseSteps.forEach((step, idx) => {
      const tr = document.createElement("tr");
      tr.id = `step-row-${idx}`;
      
      // format stack from bottom to top
      const stackCopy = [...step.stack].reverse().join(" ");
      const remInput = step.remaining.join(" ");
      
      tr.innerHTML = `
        <td>${step.step}</td>
        <td style="font-family:var(--font-mono);">${stackCopy}</td>
        <td style="font-family:var(--font-mono);">${remInput}</td>
        <td>${step.action}</td>
      `;
      traceTableBody.appendChild(tr);
    });

    updateStepUI();
  }

  // --- Step Playback Controls ---
  function updateStepUI() {
    // Highlight active step
    document.querySelectorAll(".trace-table tbody tr").forEach((tr, idx) => {
      tr.classList.remove("active-step", "accepted-step", "rejected-step");
      if (idx === currentStepIdx) {
        tr.classList.add("active-step");
        // Scroll active step into view inside table container
        tr.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    });

    // If on the last step, apply final styling color
    if (currentStepIdx === parseSteps.length - 1) {
      const lastRow = document.getElementById(`step-row-${currentStepIdx}`);
      const lastStep = parseSteps[currentStepIdx];
      if (lastRow) {
        if (lastStep.status === "accepted") lastRow.classList.add("accepted-step");
        if (lastStep.status === "rejected") lastRow.classList.add("rejected-step");
      }
    }

    stepCounter.textContent = `Step ${currentStepIdx + 1} / ${parseSteps.length}`;
    
    // Disable/Enable buttons
    stepFirstBtn.disabled = currentStepIdx === 0;
    stepPrevBtn.disabled = currentStepIdx === 0;
    stepNextBtn.disabled = currentStepIdx === parseSteps.length - 1;
    stepLastBtn.disabled = currentStepIdx === parseSteps.length - 1;
  }

  stepFirstBtn.addEventListener("click", () => {
    stopAutoPlay();
    currentStepIdx = 0;
    updateStepUI();
  });

  stepPrevBtn.addEventListener("click", () => {
    stopAutoPlay();
    if (currentStepIdx > 0) {
      currentStepIdx--;
      updateStepUI();
    }
  });

  stepNextBtn.addEventListener("click", () => {
    stopAutoPlay();
    if (currentStepIdx < parseSteps.length - 1) {
      currentStepIdx++;
      updateStepUI();
    }
  });

  stepLastBtn.addEventListener("click", () => {
    stopAutoPlay();
    currentStepIdx = parseSteps.length - 1;
    updateStepUI();
  });

  function stopAutoPlay() {
    if (autoPlayInterval) {
      clearInterval(autoPlayInterval);
      autoPlayInterval = null;
      stepAutoBtn.innerHTML = "▶▶";
      stepAutoBtn.title = "Auto-play";
    }
  }

  stepAutoBtn.addEventListener("click", () => {
    if (autoPlayInterval) {
      stopAutoPlay();
    } else {
      stepAutoBtn.innerHTML = "⏸";
      stepAutoBtn.title = "Pause Auto-play";
      
      if (currentStepIdx === parseSteps.length - 1) {
        currentStepIdx = 0;
      }
      
      autoPlayInterval = setInterval(() => {
        if (currentStepIdx < parseSteps.length - 1) {
          currentStepIdx++;
          updateStepUI();
        } else {
          stopAutoPlay();
        }
      }, 1000);
    }
  });

});
