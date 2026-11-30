// Dynamic option fields for the poll creation form, plus client-side checks.
// The server re-validates everything; these checks only give faster feedback.
(function () {
  "use strict";

  var form = document.getElementById("poll-form");
  if (!form) return;

  var MIN = parseInt(form.dataset.minOptions, 10);
  var MAX = parseInt(form.dataset.maxOptions, 10);
  var list = document.getElementById("option-list");
  var addButton = document.getElementById("option-add");
  var errorBox = document.getElementById("option-errors");
  var questionInput = form.querySelector('[name="question"]');

  function rows() {
    return list.querySelectorAll(".option-row");
  }

  function renumber() {
    rows().forEach(function (row, index) {
      var number = index + 1;
      var input = row.querySelector("input");
      var label = row.querySelector("label");
      input.id = "option-" + number;
      input.placeholder = "Seçenek " + number;
      label.htmlFor = input.id;
      label.textContent = "Seçenek " + number;
    });
  }

  function refresh() {
    var count = rows().length;
    rows().forEach(function (row) {
      row.querySelector(".option-remove").hidden = count <= MIN;
    });
    addButton.hidden = count >= MAX;
    renumber();
  }

  function addRow() {
    if (rows().length >= MAX) return;
    var template = rows()[0];
    var row = template.cloneNode(true);
    row.querySelector("input").value = "";
    list.appendChild(row);
    refresh();
    row.querySelector("input").focus();
  }

  function removeRow(row) {
    if (rows().length <= MIN) return;
    var next = row.nextElementSibling || row.previousElementSibling;
    row.remove();
    refresh();
    if (next) next.querySelector("input").focus();
  }

  function showErrors(messages) {
    errorBox.textContent = "";
    messages.forEach(function (message) {
      var p = document.createElement("p");
      p.className = "field-error";
      p.textContent = message;
      errorBox.appendChild(p);
    });
  }

  function validate() {
    var messages = [];
    var question = questionInput.value.trim();
    if (question.length < 5) messages.push("Soru en az 5 karakter olmalı.");
    if (question.length > 200) messages.push("Soru en fazla 200 karakter olabilir.");

    var values = [];
    rows().forEach(function (row) {
      var value = row.querySelector("input").value.trim();
      if (value) values.push(value);
    });
    if (values.length < MIN) messages.push("En az " + MIN + " seçenek girmelisin.");
    if (values.some(function (v) { return v.length > 100; })) {
      messages.push("Her seçenek en fazla 100 karakter olabilir.");
    }
    var seen = {};
    values.forEach(function (value) {
      var key = value.toLocaleLowerCase("tr");
      if (seen[key]) messages.push("“" + value + "” seçeneği birden fazla kez yazılmış.");
      seen[key] = true;
    });
    return messages;
  }

  addButton.addEventListener("click", addRow);

  list.addEventListener("click", function (event) {
    if (event.target.classList.contains("option-remove")) {
      removeRow(event.target.closest(".option-row"));
    }
  });

  form.addEventListener("submit", function (event) {
    var messages = validate();
    if (messages.length) {
      event.preventDefault();
      showErrors(messages);
      errorBox.scrollIntoView({ block: "center" });
    }
  });

  refresh();
})();
