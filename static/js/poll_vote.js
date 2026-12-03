// Voting on the poll detail page: send the vote with fetch, then show results without reloading.
// Visitors without an account are remembered only in this browser's localStorage ("voted_polls");
// that information is never sent to the server.
(function () {
  "use strict";

  // Confirmation dialog for the owner's delete button.
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  var poll = document.getElementById("poll");
  if (!poll) return;

  var STORAGE_KEY = "voted_polls";
  var pollId = poll.dataset.pollId;
  var isMember = poll.dataset.member === "1";
  var voteView = document.getElementById("vote-view");
  var resultsView = document.getElementById("results-view");
  var showResultsButton = document.getElementById("show-results");
  var backButton = document.getElementById("back-to-vote");
  var statusBox = document.getElementById("vote-status");
  var csrfToken = poll.querySelector('[name="csrfmiddlewaretoken"]').value;

  function readVoted() {
    try {
      var data = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "{}");
      return data && typeof data === "object" ? data : {};
    } catch (error) {
      return {};
    }
  }

  function rememberVote(optionId) {
    try {
      var data = readVoted();
      data[pollId] = optionId;
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    } catch (error) {
      // Storage may be unavailable (private mode); voting still worked.
    }
  }

  function showResults(options) {
    voteView.hidden = true;
    resultsView.hidden = false;
    backButton.hidden = !options.canGoBack;
  }

  function showVote() {
    resultsView.hidden = true;
    voteView.hidden = false;
  }

  function markChosen(optionId) {
    resultsView.querySelectorAll(".result").forEach(function (row) {
      var chosen = String(row.dataset.optionId) === String(optionId);
      row.classList.toggle("result-chosen", chosen);
      row.querySelector(".result-mine").textContent = chosen ? " ✓ Senin oyun" : "";
    });
  }

  function renderResults(data) {
    data.options.forEach(function (option) {
      var row = resultsView.querySelector('.result[data-option-id="' + option.id + '"]');
      if (!row) return;
      row.querySelector(".result-bar").style.width = option.percent + "%";
      row.querySelector(".result-percent").textContent = "%" + option.percent;
      row.querySelector(".result-votes").textContent = option.votes;
    });
    document.getElementById("total-votes").textContent = data.total_votes;
    if (data.chosen_option_id) markChosen(data.chosen_option_id);
  }

  function setBusy(busy) {
    voteView.querySelectorAll(".vote-option").forEach(function (button) {
      button.disabled = busy;
    });
  }

  function vote(optionId) {
    setBusy(true);
    statusBox.textContent = "Oyun gönderiliyor…";
    fetch(poll.dataset.voteUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({ option_id: Number(optionId) }),
    })
      .then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok, status: response.status, data: data };
        });
      })
      .then(function (result) {
        if (result.ok) {
          if (!isMember) rememberVote(result.data.chosen_option_id);
          renderResults(result.data);
          showResults({ canGoBack: false });
          statusBox.textContent = "Oyun kaydedildi.";
        } else if (result.status === 409) {
          // Already voted (e.g. in another tab): reload to show the stored vote.
          window.location.reload();
        } else {
          statusBox.textContent = result.data.error || "Bir hata oluştu, tekrar dene.";
          setBusy(false);
        }
      })
      .catch(function () {
        statusBox.textContent = "Bağlantı hatası, tekrar dene.";
        setBusy(false);
      });
  }

  voteView.addEventListener("click", function (event) {
    var button = event.target.closest(".vote-option");
    if (button) vote(button.dataset.optionId);
  });

  showResultsButton.addEventListener("click", function () {
    showResults({ canGoBack: true });
    backButton.focus();
  });

  backButton.addEventListener("click", function () {
    showVote();
    showResultsButton.focus();
  });

  // Initial state: members who voted are rendered in results mode by the server.
  // Visitors who voted in this browser go straight to results too.
  if (!isMember) {
    var previous = readVoted()[pollId];
    if (previous) {
      markChosen(previous);
      showResults({ canGoBack: false });
    }
  }
})();
