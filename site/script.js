// loads the events and makes the cards

let allEvents = [];
let showCount = 30;

const eventList = document.getElementById("event-list");
const moreButton = document.getElementById("more-btn");
const message = document.getElementById("message");

// the texts are from other websites, so don't let html from them in my page
function safe(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML.replaceAll('"', "&quot;");
}

// date in berlin like 2026-12-25
function getToday() {
  return new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Berlin" });
}

function showDate(day) {
  return new Date(day + "T12:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}

function names(group, values) {
  const result = [];
  for (let i = 0; i < values.length; i++) {
    result.push(t(group + "_" + values[i]));
  }
  return result.join(", ");
}

function row(label, value) {
  if (!value) {
    return "";
  }
  return "<p><b>" + t(label) + ":</b> " + value + "</p>";
}

function makeCard(e) {
  let when = showDate(e.date);
  if (e.end_date != e.date) {
    when += " - " + showDate(e.end_date);
  }
  if (e.time) {
    when += ", " + e.time;
  }
  if (e.end_time) {
    when += " - " + e.end_time;
  }

  let price = t("not_known");
  if (e.price == 0) {
    price = t("price_0");
  } else if (e.price != null) {
    price = e.price + " €";
  }

  let place = safe(e.place + " " + e.zip);
  if (e.where == "online") {
    place = t("where_online");
  }

  let link = "";
  if (e.url != "") {
    link = '<a href="' + safe(e.url) + '" target="_blank">' + t("event_page") + "</a>";
  }

  return '<div class="box card">' +
    '<p class="types">' + names("type", e.types) + "</p>" +
    '<h3>' + safe(e.title) + "</h3>" +
    '<p class="when">' + when + "</p>" +
    '<p>' + place + "</p>" +
    '<div class="facts">' +
      row("price", price) +
      row("duration", e.minutes ? e.minutes + " " + t("min") : "") +
      row("where", t("where_" + e.where)) +
      row("activity", t("activity_" + e.activity)) +
      row("language", names("language", e.languages)) +
    "</div>" +
    "<details><summary>" + t("details") + "</summary>" +
      row("bring", safe(e.bring)) +
      row("extra", safe(e.extra_cost)) +
      row("facilities", names("facilities", e.facilities)) +
      '<p class="text">' + safe(e.text) + "</p>" +
    "</details>" + link + "</div>";
}

function drawList() {
  let code = "";
  for (let i = 0; i < allEvents.length && i < showCount; i++) {
    code += makeCard(allEvents[i]);
  }
  eventList.innerHTML = code;
  message.textContent = allEvents.length + " " + t("events_found");
  moreButton.style.display = allEvents.length > showCount ? "block" : "none";
}

function loadEvents() {
  // the date is there so the browser doesn't use an old copy
  fetch("events.json?" + Date.now())
    .then(function (response) {
      return response.json();
    })
    .then(function (data) {
      allEvents = [];
      for (let i = 0; i < data.events.length; i++) {
        const e = data.events[i];
        if (e.end_date >= getToday()) {
          allEvents.push(e);
        }
      }
      document.getElementById("updated").textContent = data.updated;
      drawList();
    })
    .catch(function (error) {
      console.log(error);
      message.textContent = t("load_error");
    });
}

moreButton.addEventListener("click", function () {
  showCount += 30;
  drawList();
});

message.textContent = t("loading");
loadEvents();
