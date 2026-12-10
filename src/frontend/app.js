/* Plain browser client. The server owns profile validation and all agent work.
   Untrusted chat/tool values are rendered as text, never inserted as HTML. */
"use strict";
const SESSION_KEY = "roger.session";
const HIDDEN_SCHOOLS_KEY = "roger.hiddenSchools";
const SCHOOL_CARD_LIMIT = 3;
const $ = (selector) => document.querySelector(selector);
const state = { session: null, busy: false, pendingMessage: null, hiddenProgramIds: new Set() };
const money = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD", maximumFractionDigits: 0});
const numericFields = new Set(["annual_budget", "singles_rating", "doubles_rating", "athletic_fit_weight", "academic_weight"]);
const arrayFields = new Set(["states"]);

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function notice(message = "", error = false) {
  const node = $("#notice");
  node.textContent = message;
  node.hidden = !message;
  node.classList.toggle("error", error);
}
function setBusy(busy) {
  state.busy = busy;
  document.querySelectorAll("button, input, select, textarea").forEach(node => {if (!node.hasAttribute("data-ui-control")) node.disabled = busy;});
  $("#working").hidden = !busy;
  $("#send").textContent = busy ? "Working…" : "Send";
}
async function request(path, method = "GET", body) {
  const response = await fetch(path, {
    method, headers: {"Content-Type": "application/json"},
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) {
    let detail = payload.detail || "Something went wrong. Please try again.";
    if (typeof detail !== "string") detail = JSON.stringify(detail);
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return payload;
}
function basePath() {return `/api/sessions/${state.session.id}`;}
function storeSessionId(id) {
  state.hiddenProgramIds = new Set();
  try {
    const saved = JSON.parse(sessionStorage.getItem(HIDDEN_SCHOOLS_KEY) || "null");
    if (saved?.sessionId === id && Array.isArray(saved.programIds)) {
      state.hiddenProgramIds = new Set(saved.programIds.filter(value => typeof value === "string"));
    }
  } catch (_) { /* Keep card preferences in memory if browser storage is unavailable. */ }
  try {sessionStorage.setItem(SESSION_KEY, id);} catch (_) {notice("Browser session storage is unavailable; a refresh will start over.");}
}
function saveHiddenSchools() {
  try {
    sessionStorage.setItem(HIDDEN_SCHOOLS_KEY, JSON.stringify({sessionId: state.session.id, programIds: [...state.hiddenProgramIds]}));
  } catch (_) { /* Hiding cards still works for the current page. */ }
}
function formatAmount(amount) {return amount === null ? "Not available" : money.format(amount);}
function renderMessages() {
  const container = $("#messages");
  container.replaceChildren();
  const messages = state.session.messages.length ? state.session.messages : [{
    role: "assistant", content: "Hi, I'm Roger. If you haven't set your profile yet, take a moment to do that and click Save profile before we continue. Then ask me a specific question about your recruiting goals or a school.",
  }];
  const displayed = [...messages];
  if (state.pendingMessage !== null) displayed.push({role: "user", content: state.pendingMessage});
  if (state.busy && state.pendingMessage !== null) displayed.push({role: "assistant", content: "Roger is working…"});
  displayed.forEach(message => {
    const node = element("div", `message ${message.role}`);
    node.append(element("span", "speaker", message.role === "user" ? "YOU" : "ROGER"));
    // Minimal bold rendering with text nodes; no HTML interpretation.
    message.content.split(/(\*\*[^*]+\*\*)/g).forEach(part => {
      node.append(part.startsWith("**") && part.endsWith("**")
        ? element("strong", "", part.slice(2, -2)) : document.createTextNode(part));
    });
    container.append(node);
    if (message.role === "assistant") {
      for (const call of message.tool_calls || []) {
        const item = element("details", "tool-call");
        item.append(element("summary", "", `Tool call · ${call.name} · ${call.duration_ms} ms${call.succeeded ? "" : " · error"}`));
        item.append(element("pre", "", JSON.stringify({arguments: call.arguments, result: call.result}, null, 2)));
        container.append(item);
      }
    }

  });
  container.scrollTop = container.scrollHeight;
}
function formatRankingBalance(weight) {
  const academics = Math.round(weight * 100);
  return `${academics}% academics / ${100 - academics}% tennis strength`;
}
function formatFitWeight(weight) {
  const fit = Math.round(weight * 100);
  return `${fit}% athletic fit / ${100 - fit}% school strength`;
}
function updateRankingBalanceLabel() {
  $("#ranking-balance-value").textContent = formatRankingBalance(Number($("#ranking-balance").value));
  $("#fit-weight-value").textContent = formatFitWeight(Number($("#fit-weight").value));
}
function renderProfile() {
  const form = $("#profile-form");
  Object.entries(state.session.profile).forEach(([key, value]) => {
    if (key === "divisions") {
      form.querySelectorAll('input[name="divisions"]').forEach(field => {
        field.checked = value.includes(field.value);
      });
      return;
    }
    const field = form.elements.namedItem(key);
    if (!field) return;
    if (Array.isArray(value)) field.value = value.join(", ");
    else field.value = value === null ? "" : value;
  });
  updateRankingBalanceLabel();
  $("#reanalysis").hidden = !state.session.analysis_stale || !form.hidden;
  const profile = state.session.profile;
  const summary = $("#profile-summary");
  summary.replaceChildren();
  const fields = [
    ["Recruit", [profile.name, profile.team ? `${profile.team}'s tennis` : null].filter(Boolean).join(" · ")],
    ["Arrival", profile.arrival_season],
    ["UTR", [profile.singles_rating !== null ? `Singles ${profile.singles_rating}` : null, profile.doubles_rating !== null ? `Doubles ${profile.doubles_rating}` : null].filter(Boolean).join(" · ")],
    ["School preference", formatRankingBalance(profile.academic_weight)],
    ["Fit weight", formatFitWeight(profile.athletic_fit_weight)],
    ["Athletic priority", profile.athletic_priority || "Not set"],
    ["Must-play requirements", [profile.singles_required ? `Singles, ${profile.singles_start_year || "start year not set"}` : null, profile.doubles_required ? `Doubles, ${profile.doubles_start_year || "start year not set"}` : null].filter(Boolean).join(" · ") || "None specified"],
    ["Subject / major", profile.major],
    ["Required divisions", profile.divisions.map(value => {
      const option = Array.from(form.querySelectorAll('input[name="divisions"]')).find(field => field.value === value);
      return option ? option.parentElement.textContent.trim() : value;
    }).join(", ") || "Any division"],
    ["Location", profile.states.length ? `${profile.states.join(", ")} (${profile.location_strength})` : "Any location"],
    ["Annual fees budget", profile.annual_budget === null ? "No ceiling set" : money.format(profile.annual_budget)],
  ];
  fields.forEach(([label, value]) => {
    const row = element("div");
    row.append(element("dt", "", label), element("dd", "", value || "Not set"));
    summary.append(row);
  });
  const hasProfile = [profile.name, profile.team, profile.arrival_season, profile.major, profile.athletic_priority].some(Boolean)
    || profile.singles_rating !== null || profile.doubles_rating !== null || profile.annual_budget !== null || profile.states.length > 0;
  $("#profile-prompt").textContent = hasProfile ? "Edit your preferences at any time." : "Set your profile to get started.";
}
function appendAthleticWarnings(container, fit) {
  [...fit.development_warnings, ...fit.exclusion_reasons, ...fit.unavailable_reasons].forEach(message => container.append(element("p", "fit-warning", message)));
}
function formatScore(value) {
  return value === null ? "Unavailable" : `${value.toFixed(1)} / 100`;
}
function showFitAssessment(entry) {
  const fit = entry.details.athletic_fit;
  const opportunity = fit.opportunity;
  const content = $("#fit-content");
  content.replaceChildren();
  content.append(element("h3", "", entry.college));
  [["Singles fit", fit.singles_score], ["Doubles fit", fit.doubles_score], ["Combined fit", opportunity.score]].forEach(([label, score]) => {
    content.append(element("p", "ranking-score", `${label}: ${formatScore(score)}`));
  });
  content.append(element("p", "muted", "These are heuristic scores, not probabilities or guaranteed playing places. Combined fit weights singles and doubles equally; recommendations use your saved athletic priority."));
  const number = value => value === null ? "unknown" : value.toFixed(2);
  opportunity.components.forEach(component => content.append(element("p", "muted", `${component.discipline}: your UTR ${number(component.recruit_rating)}; returning-roster lower quartile ${number(component.benchmark)}; gap ${number(component.rating_gap)}; rating score ${number(component.rating_score)} / 100.`)));
  content.append(element("p", "muted", `${opportunity.senior_count} of ${opportunity.roster_count} listed players are seniors; turnover adjustment +${number(opportunity.senior_bonus)} points, applied once. ${opportunity.assumption}`));
  content.append(element("p", "muted", "Rating score = 50 + 25 × UTR gap, bounded to 0–100. Add the senior adjustment, then cap at 100. Combined fit averages the two rating scores before adding that adjustment."));
  content.append(element("p", "muted", opportunity.limitation));
  opportunity.unavailable_reasons.forEach(reason => content.append(element("p", "muted", reason)));
  appendAthleticWarnings(content, fit);
  $("#fit-assessment").showModal();
}
function renderPrograms() {
  const container = $("#programs");
  container.replaceChildren();
  const visible = state.session.shortlist.filter(entry => !state.hiddenProgramIds.has(entry.program_id)).slice(0, SCHOOL_CARD_LIMIT);
  const hiddenCount = state.session.shortlist.filter(entry => state.hiddenProgramIds.has(entry.program_id)).length;
  $("#program-section").hidden = state.session.shortlist.length === 0;
  $("#view-schools").hidden = state.session.shortlist.length === 0;
  $("#view-schools").textContent = `View schools (${visible.length})`;
  $("#school-count").textContent = `Showing ${visible.length} of ${state.session.shortlist.length} shortlist schools`;
  $("#restore-schools").hidden = hiddenCount === 0;
  if (!visible.length && state.session.shortlist.length) container.append(element("p", "empty", "All school cards are hidden. Your shortlist is unchanged."));
  visible.forEach(entry => {
    const comparison = entry.comparison;
    const program = comparison.program;
    const card = element("article", "program-card");
    card.append(element("span", "badge", `${program.team.toUpperCase()} · ${program.division}`));
    const heading = element("div", "program-heading");
    heading.append(element("h3", "", program.college));
    const dismiss = element("button", "dismiss-school", "×");
    dismiss.setAttribute("aria-label", `Hide ${program.college} (${program.team}) from front page`);
    dismiss.title = "Hide from front page; keep in shortlist";
    dismiss.addEventListener("click", () => {
      if (state.busy) return;
      state.hiddenProgramIds.add(program.id);
      saveHiddenSchools();
      renderPrograms();
    });
    heading.append(dismiss);
    card.append(heading);
    if (comparison.temporary) card.append(element("p", "badge", "TEMPORARY COMPARISON · PROFILE UNCHANGED"));
    comparison.institutions.forEach(member => {
      const section = element("div", "institution");
      section.append(element("p", "", member.institution.campus || `${member.institution.city || "Unknown city"}, ${member.institution.state || "Unknown state"}`));
      section.append(element("p", "cost", formatAmount(member.cost.tuition_and_fees)));
      section.append(element("p", "cost-label", `${member.cost.basis} tuition + required fees · ${member.cost.period}`));
      section.append(element("p", "muted", `Food & housing: ${formatAmount(member.cost.food_and_housing)} (separate)`));
      if (member.cost.budget !== null) section.append(element("p", "", `Budget check: ${member.cost.status} · Remaining: ${formatAmount(member.cost.budget_remaining)}`));
      if (member.failures.length || member.unknowns.length) section.append(element("p", "muted", [...member.failures, ...member.unknowns].join(". ")));
      if (member.matching_subjects.length) section.append(element("p", "muted", member.matching_subjects.slice(0, 3).map(subject => `${subject.subject} · ${subject.credential}`).join("; ") + " (reported completions)"));
      card.append(section);
    });
    const ranking = entry.details.recommendation;
    card.append(element("p", "ranking-score", `Recommendation score: ${formatScore(ranking.score)}`));
    card.append(element("p", "muted", formatRankingBalance(ranking.academic_weight)));
    if (ranking.academic.rankings.length) {
      card.append(element("p", "muted", `Overall academics, ${ranking.academic.institution_name}: ${ranking.academic.rankings.map(record => `${record.publisher}: ${record.rank}${record.edition ? ` (${record.edition})` : ""}`).join("; ")}`));
    }
    ranking.unavailable_reasons.forEach(reason => card.append(element("p", "muted", reason)));
    appendAthleticWarnings(card, entry.details.athletic_fit);
    const button = element("button", "secondary", state.session.shortlist.some(entry => entry.program_id === program.id) ? "Saved to shortlist ✓" : "Save to shortlist +");
    button.addEventListener("click", () => {
      if (state.session.shortlist.some(entry => entry.program_id === program.id)) {
        notice("This program is already saved. Edit its notes in your shortlist.");
        return;
      }
      mutate(`/shortlist/${program.id}`, "PUT", {notes: ""});
    });
    const actions = element("div", "button-row");
    const explore = element("button", "quiet", "Explore");
    explore.addEventListener("click", () => sendMessage(`Tell me about ${program.college}'s ${program.team.toLowerCase()}'s tennis program and academics.`));
    const assess = element("button", "quiet", "Assess fit");
    assess.addEventListener("click", () => showFitAssessment(entry));
    actions.append(explore, assess, button);
    card.append(actions);
    container.append(card);
  });
}
function renderShortlist() {
  const container = $("#shortlist");
  container.replaceChildren();
  $("#open-shortlist").textContent = `Shortlist (${state.session.shortlist.length})`;
  $("#shortlist-count").textContent = `${state.session.shortlist.length} SAVED`;
  if (!state.session.shortlist.length) container.append(element("p", "empty", "Recommended schools will appear here automatically. You can also save schools individually."));
  state.session.shortlist.forEach(entry => {
    const card = element("div", "shortlist-item");
    card.append(element("h3", "", entry.college));
    card.append(element("span", "muted", `${entry.team}'s program`));
    const details = entry.details;
    const facts = element("dl", "shortlist-facts");
    const average = (value, count) => value === null ? "Not available" : `${value.toFixed(2)} (${count} players)`;
    const rows = [
      ["Coach", details.coach_names.length ? details.coach_names.join(", ") : "Not available"],
      ["Average singles UTR", average(details.average_singles_utr, details.singles_rating_count)],
      ["Average doubles UTR", average(details.average_doubles_utr, details.doubles_rating_count)],
      ["Seniors graduating (assumed)", String(details.opportunity.senior_count)],
      ["Recommendation score", formatScore(details.recommendation.score)],
      ["School preference", formatRankingBalance(details.recommendation.academic_weight)],
      ["Fit weight", formatFitWeight(details.recommendation.athletic_fit_weight)],
    ];
    rows.forEach(([label, value]) => {
      const row = element("div");
      row.append(element("dt", "", label), element("dd", "", value));
      facts.append(row);
    });
    card.append(facts);
    appendAthleticWarnings(card, details.athletic_fit);
    card.append(element("p", "muted", "Averages use available ratings across the whole team. Recommendations combine your academic/tennis preference with athletic fit using your saved weights."));
    card.append(element("p", "muted", details.opportunity.assumption));
    if (details.opportunity.score === null) card.append(element("p", "muted", details.opportunity.unavailable_reasons.join(". ")));
    const notes = element("textarea");
    notes.value = entry.notes;
    notes.rows = 2;
    notes.maxLength = 4000;
    notes.setAttribute("aria-label", `Notes for ${entry.college}`);
    notes.placeholder = "Your notes…";
    card.append(notes);
    const buttons = element("div", "button-row");
    const save = element("button", "quiet", "Save notes");
    save.addEventListener("click", () => mutate(`/shortlist/${entry.program_id}`, "PUT", {notes: notes.value}));
    const remove = element("button", "quiet", "Remove");
    remove.addEventListener("click", () => mutate(`/shortlist/${entry.program_id}`, "DELETE"));
    const explore = element("button", "quiet", "Explore school");
    explore.addEventListener("click", () => {
      $("#shortlist-drawer").close();
      sendMessage(`Tell me about ${entry.college}'s ${entry.team.toLowerCase()}'s tennis program.`);
    });
    const assess = element("button", "quiet", "Assess fit");
    assess.addEventListener("click", () => {
      $("#shortlist-drawer").close();
      showFitAssessment(entry);
    });
    buttons.append(explore, assess, save, remove);
    card.append(buttons);
    container.append(card);
  });
}
function render() {renderMessages(); renderProfile(); renderPrograms(); renderShortlist();}
async function handleFailure(error) {
  if (error.status === 404 && error.message.includes("Session not found")) {
    state.session = await request("/api/sessions", "POST");
    storeSessionId(state.session.id);
    render();
    notice("The backend no longer has your session, so a fresh session was created. Your unsent message is still in the input.", true);
  } else notice(error.message || "Could not connect. Your unsent input is preserved. Please try again.", true);
}
async function mutate(suffix, method, body, successMessage = "Saved.") {
  if (state.busy) return false;
  setBusy(true);
  try {
    state.session = await request(basePath() + suffix, method, body);
    render();
    notice(state.session.analysis_stale ? "Profile saved. Would you like an updated analysis?" : successMessage);
    return true;
  } catch (error) {await handleFailure(error); return false;}
  finally {setBusy(false);}
}
async function sendMessage(query) {
  if (state.busy || !query.trim()) return;
  state.pendingMessage = query;
  $("#query").value = "";
  setBusy(true);
  renderMessages();
  notice();
  try {
    const result = await request(basePath() + "/chat", "POST", {query});
    state.session = result.session;
    state.pendingMessage = null;
    $("#query").value = "";
    render();
    if (["failed", "unavailable", "timed_out", "insufficient"].includes(result.outcome.review_status)) notice(result.outcome.message, true);
  } catch (error) {
    $("#query").value = query;
    await handleFailure(error);
  }
  finally {setBusy(false); renderMessages(); $("#query").focus();}
}
$("#ranking-balance").addEventListener("input", updateRankingBalanceLabel);
$("#fit-weight").addEventListener("input", updateRankingBalanceLabel);
$("#close-assessment").addEventListener("click", () => $("#fit-assessment").close());
$("#chat-form").addEventListener("submit", event => {event.preventDefault(); sendMessage($("#query").value);});
$("#query").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {event.preventDefault(); sendMessage(event.target.value);}
});
document.querySelectorAll("[data-query]").forEach(button => button.addEventListener("click", () => sendMessage(button.dataset.query)));
$("#reanalyze").addEventListener("click", () => sendMessage("Please update my analysis using my confirmed profile."));
$("#profile-form").addEventListener("submit", event => {
  event.preventDefault();
  const changes = {};
  Array.from(event.target.elements).forEach(field => {
    if (!field.name || field.name === "divisions") return;
    let value;
    if (numericFields.has(field.name)) value = field.value.trim() === "" ? null : Number(field.value);
    else if (arrayFields.has(field.name)) value = field.value.split(/,/).map(item => item.trim()).filter(Boolean);
    else value = field.value.trim() || null;
    if (["states", "residency_state"].includes(field.name) && value) value = Array.isArray(value) ? value.map(item => item.toUpperCase()) : value.toUpperCase();
    if (["annual_budget", "states"].includes(field.name) || JSON.stringify(value) !== JSON.stringify(state.session.profile[field.name])) changes[field.name] = value;
  });
  const divisions = Array.from(event.target.querySelectorAll('input[name="divisions"]:checked'), field => field.value);
  if (JSON.stringify(divisions) !== JSON.stringify(state.session.profile.divisions)) changes.divisions = divisions;
  mutate("/profile", "PATCH", {changes}, "Profile saved.").then(saved => {
    if (saved) {
      setProfileEditing(false);
    }
  });
});
$("#new-session").addEventListener("click", async () => {
  if (state.busy || !confirm("Start a fresh session? Your current tab will switch to an empty profile and conversation.")) return;
  setBusy(true);
  try {state.pendingMessage = null; state.session = await request("/api/sessions", "POST"); storeSessionId(state.session.id); render(); setProfileEditing(false); notice("New session ready.");}
  catch (error) {notice(error.message, true);} finally {setBusy(false);}
});
function setProfileEditing(editing) {
  const panel = $(".profile-panel");
  $("#profile-form").hidden = !editing;
  $("#profile-summary").hidden = editing;
  $("#profile-prompt").hidden = editing;
  $("#reanalysis").hidden = editing || !state.session.analysis_stale;
  $("#edit-profile").textContent = editing ? "Cancel" : "Edit profile";
  $("#edit-profile").setAttribute("aria-expanded", String(editing));
  panel.scrollTop = 0;
  panel.classList.toggle("is-editing", editing);
  if (editing) $("#profile-form").elements.namedItem("name").focus({preventScroll: true});
  else $("#edit-profile").focus({preventScroll: true});
}
$("#edit-profile").addEventListener("click", () => {
  const editing = $("#profile-form").hidden;
  if (!editing) renderProfile();
  setProfileEditing(editing);
});
$("#restore-schools").addEventListener("click", () => {
  if (state.busy) return;
  state.hiddenProgramIds.clear();
  saveHiddenSchools();
  renderPrograms();
});
$("#open-shortlist").addEventListener("click", () => $("#shortlist-drawer").showModal());
$("#close-shortlist").addEventListener("click", () => $("#shortlist-drawer").close());
document.querySelectorAll("[data-prefill]").forEach(button => button.addEventListener("click", () => {
  $("#query").value = button.dataset.prefill;
  $("#query").focus();
}));
async function initialize() {
  setBusy(true);
  try {
    let id;
    try {id = sessionStorage.getItem(SESSION_KEY);} catch (_) {id = null;}
    if (id) {
      try {state.session = await request(`/api/sessions/${id}`);}
      catch (error) {if (error.status !== 404) throw error; notice("The backend restarted or your previous session is unavailable. Starting fresh.");}
    }
    if (!state.session) state.session = await request("/api/sessions", "POST");
    storeSessionId(state.session.id);
    render();
  } catch (error) {notice(`Could not start Roger: ${error.message}. Refresh to try again.`, true);}
  finally {if (state.session) setBusy(false);}
}
initialize();
