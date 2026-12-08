/* Plain browser client. The server owns profile validation and all agent work.
   Untrusted chat/tool values are rendered as text, never inserted as HTML. */
"use strict";
const SESSION_KEY = "roger.session";
const $ = (selector) => document.querySelector(selector);
const state = { session: null, busy: false, pendingMessage: null, draftGuidance: null };
const money = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD", maximumFractionDigits: 0});
const numericFields = new Set(["annual_budget", "singles_rating", "doubles_rating"]);
const arrayFields = new Set(["states", "divisions", "video_links"]);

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
  document.querySelectorAll("button, input, select, textarea").forEach(node => {node.disabled = busy;});
  $("#working").hidden = !busy;
  $("#send").textContent = busy ? "Working…" : "Send ↗";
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
  try {sessionStorage.setItem(SESSION_KEY, id);} catch (_) {notice("Browser session storage is unavailable; a refresh will start over.");}
}
function formatAmount(amount) {return amount === null ? "Not available" : money.format(amount);}
function renderMessages() {
  const container = $("#messages");
  container.replaceChildren();
  const messages = state.session.messages.length ? state.session.messages : [{
    role: "assistant", content: "Hi, I'm Roger. If you haven't set your profile yet, take a moment to do that and click Save profile before we continue. Then ask me a specific question about your recruiting goals or a school.",
  }];
  const displayed = [...messages];
  if (state.draftGuidance !== null) displayed.push({role: "assistant", content: state.draftGuidance});
  if (state.pendingMessage !== null) displayed.push({role: "user", content: state.pendingMessage});
  if (state.busy && state.pendingMessage !== null) displayed.push({role: "assistant", content: "Roger is working…"});
  displayed.forEach(message => {
    if (message.role === "assistant") {
      for (const call of message.tool_calls || []) {
        const item = element("details", "tool-call");
        item.append(element("summary", "", `Tool call · ${call.name} · ${call.duration_ms} ms${call.succeeded ? "" : " · error"}`));
        item.append(element("pre", "", JSON.stringify({arguments: call.arguments, result: call.result}, null, 2)));
        container.append(item);
      }
    }
    const node = element("div", `message ${message.role}`);
    node.append(element("span", "speaker", message.role === "user" ? "YOU" : "ROGER"));
    // Minimal bold rendering with text nodes; no HTML interpretation.
    message.content.split(/(\*\*[^*]+\*\*)/g).forEach(part => {
      node.append(part.startsWith("**") && part.endsWith("**")
        ? element("strong", "", part.slice(2, -2)) : document.createTextNode(part));
    });
    container.append(node);
  });
  container.scrollTop = container.scrollHeight;
  $("#suggestions").hidden = state.session.messages.length > 0 || state.pendingMessage !== null;
}
function renderProfile() {
  const form = $("#profile-form");
  Object.entries(state.session.profile).forEach(([key, value]) => {
    const field = form.elements.namedItem(key);
    if (!field) return;
    if (field.type === "checkbox") field.checked = Boolean(value);
    else if (Array.isArray(value)) field.value = value.join(key === "video_links" ? "\n" : ", ");
    else field.value = value === null ? "" : value;
  });
  $("#reanalysis").hidden = !state.session.analysis_stale;
}
function renderPrograms() {
  const container = $("#programs");
  container.replaceChildren();
  $("#program-section").hidden = state.session.programs.length === 0;
  state.session.programs.forEach(comparison => {
    const program = comparison.program;
    const card = element("article", "program-card");
    card.append(element("span", "badge", `${program.team.toUpperCase()} · ${program.division}`));
    card.append(element("h3", "", program.college));
    if (comparison.temporary) card.append(element("p", "badge", "TEMPORARY COMPARISON · PROFILE UNCHANGED"));
    card.append(element("p", "muted", "Team benchmarks: September 2026 · Test ratings"));
    comparison.institutions.forEach(member => {
      const section = element("div", "institution");
      section.append(element("p", "", member.institution.campus || `${member.institution.city || "Unknown city"}, ${member.institution.state || "Unknown state"}`));
      section.append(element("p", "cost", formatAmount(member.cost.tuition_and_fees)));
      section.append(element("p", "cost-label", `${member.cost.basis} tuition + required fees · ${member.cost.period}`));
      section.append(element("p", "muted", `Food & housing: ${formatAmount(member.cost.food_and_housing)} (separate)`));
      if (member.cost.budget !== null) section.append(element("p", "", `Budget check: ${member.cost.status} · Remaining: ${formatAmount(member.cost.budget_remaining)}`));
      if (member.failures.length || member.unknowns.length) section.append(element("p", "muted", [...member.failures, ...member.unknowns].join(". ")));
      if (member.matching_subjects.length) section.append(element("p", "muted", member.matching_subjects.slice(0, 3).map(subject => `${subject.subject} · ${subject.credential}`).join("; ") + " (reported completions)"));
      section.append(element("p", "muted", `Source: ${member.institution.source.sheet}, row ${member.institution.source.row}`));
      card.append(section);
    });
    const ratings = comparison.ratings;
    const delta = value => value === null ? "unknown" : (value > 0 ? "+" : "") + value.toFixed(2);
    card.append(element("p", "muted", `Singles vs No. 1 / 3 / 6 benchmarks: ${delta(ratings.singles_minus_first)} / ${delta(ratings.singles_minus_third)} / ${delta(ratings.singles_minus_sixth)}. Doubles vs roster median: ${delta(ratings.doubles_minus_roster_median)}.`));
    card.append(element("p", "muted", "No match histories or confirmed future roster changes. These differences do not predict lineup places."));
    const opportunity = comparison.opportunity;
    const score = element("section", "score-block");
    score.append(element("h4", "", "Recruiting opportunity score"));
    score.append(element("p", "cost", opportunity.score === null ? "Unavailable" : `${opportunity.score.toFixed(1)} / 100`));
    score.append(element("p", "muted", `${opportunity.discipline === "both" ? "Combined singles + doubles" : opportunity.discipline} · Athletic fit score, not probability`));
    const number = value => value === null ? "unknown" : value.toFixed(2);
    opportunity.components.forEach(component => {
      score.append(element("p", "muted", `${component.discipline}: your UTR ${number(component.recruit_rating)}; returning-roster lower quartile ${number(component.benchmark)}; gap ${number(component.rating_gap)}; rating score ${number(component.rating_score)} / 100. Based on ${component.returning_rating_count} ratings (${component.generated_returning_ratings} explicitly generated; ${component.missing_returning_ratings} missing).`));
    });
    if (opportunity.discipline === "both" && opportunity.rating_score !== null) score.append(element("p", "muted", `Equal average of singles and doubles rating scores: ${number(opportunity.rating_score)} / 100.`));
    score.append(element("p", "muted", `${opportunity.senior_count} of ${opportunity.roster_count} players listed as seniors; turnover adjustment +${number(opportunity.senior_bonus)} points, applied once. ${opportunity.unknown_senior_status_count} unknown senior statuses are retained in the comparison.`));
    score.append(element("p", "muted", opportunity.assumption));
    if (opportunity.unavailable_reasons.length) score.append(element("p", "muted", opportunity.unavailable_reasons.join(". ")));
    score.append(element("p", "muted", opportunity.limitation));
    card.append(score);
    const button = element("button", "secondary", state.session.shortlist.some(entry => entry.program_id === program.id) ? "Saved to shortlist ✓" : "Save to shortlist +");
    button.addEventListener("click", () => {
      if (state.session.shortlist.some(entry => entry.program_id === program.id)) {
        notice("This program is already saved. Edit its notes in your shortlist.");
        return;
      }
      mutate(`/shortlist/${program.id}`, "PUT", {notes: ""});
    });
    card.append(button);
    container.append(card);
  });
}
function renderShortlist() {
  const container = $("#shortlist");
  container.replaceChildren();
  $("#shortlist-count").textContent = `${state.session.shortlist.length} SAVED`;
  if (!state.session.shortlist.length) container.append(element("p", "empty", "Save the programs you'd like to explore further."));
  state.session.shortlist.forEach(entry => {
    const card = element("div", "shortlist-item");
    card.append(element("h3", "", entry.college));
    card.append(element("span", "muted", `${entry.team}'s program`));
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
    const draft = element("button", "quiet", "Prepare introduction ↗");
    draft.addEventListener("click", () => sendMessage(`Prepare an introduction for ${entry.college}'s ${entry.team} program. Use my saved facts and omit anything I haven't provided.`));
    const remove = element("button", "quiet", "Remove");
    remove.addEventListener("click", () => mutate(`/shortlist/${entry.program_id}`, "DELETE"));
    buttons.append(save, draft, remove);
    card.append(buttons);
    container.append(card);
  });
}
function renderDraft() {
  const draft = state.session.draft;
  $("#draft-form").hidden = !draft;
  $("#no-draft").hidden = Boolean(draft);
  $("#draft-status").textContent = draft ? (draft.user_edited ? "DRAFT READY · EDITED" : "DRAFT READY") : "NO DRAFT";
  $("#draft-subject").value = draft ? draft.subject : "";
  $("#draft-body").value = draft ? draft.body : "";
}
function render() {renderMessages(); renderProfile(); renderPrograms(); renderShortlist(); renderDraft();}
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
    if (suffix === "/profile") state.draftGuidance = null;
    render();
    notice(state.session.analysis_stale ? "Profile saved. Would you like an updated analysis?" : successMessage);
    return true;
  } catch (error) {await handleFailure(error); return false;}
  finally {setBusy(false);}
}
async function sendMessage(query) {
  if (state.busy || !query.trim()) return;
  state.draftGuidance = null;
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
    if (!field.name) return;
    let value;
    if (field.type === "checkbox") value = field.checked;
    else if (numericFields.has(field.name)) value = field.value.trim() === "" ? null : Number(field.value);
    else if (arrayFields.has(field.name)) value = field.value.split(field.name === "video_links" ? /\n/ : /,/).map(item => item.trim()).filter(Boolean);
    else value = field.value.trim() || null;
    if (["states", "residency_state"].includes(field.name) && value) value = Array.isArray(value) ? value.map(item => item.toUpperCase()) : value.toUpperCase();
    if (JSON.stringify(value) !== JSON.stringify(state.session.profile[field.name])) changes[field.name] = value;
  });
  mutate("/profile", "PATCH", {changes}, "Profile saved.");
});
$("#draft-introduction").addEventListener("click", () => {
  if (state.busy) return;
  const hasProfile = Array.from($("#profile-form").elements).some(field => {
    if (!field.name || field.name.endsWith("_strength")) return false;
    const value = state.session.profile[field.name];
    return Array.isArray(value) ? value.length > 0 : value !== null && value !== undefined && value !== false && value !== "";
  });
  if (!hasProfile) {
    state.draftGuidance = "Create your profile and click Save profile first for the best introduction. Then click Draft coach introduction again, and I'll help you choose a school and prepare it.";
    renderMessages();
    $(".conversation").scrollIntoView({behavior: "smooth", block: "start"});
    return;
  }
  sendMessage("Help me draft a coach introduction. First ask which school and program I want, then clarify any missing player facts needed for a useful introduction.");
  $(".conversation").scrollIntoView({behavior: "smooth", block: "start"});
});
$("#draft-form").addEventListener("submit", event => {
  event.preventDefault();
  mutate("/draft", "PATCH", {subject: $("#draft-subject").value, body: $("#draft-body").value}, "Introduction edits saved.");
});
$("#copy-draft").addEventListener("click", async () => {
  const subject = $("#draft-subject").value;
  const body = $("#draft-body").value;
  if (!await mutate("/draft", "PATCH", {subject, body}, "Introduction saved.")) return;
  try {
    const savedDraft = state.session.draft;
    await navigator.clipboard.writeText(`Subject: ${savedDraft.subject}\n\n${savedDraft.body}`);
    $("#draft-status").textContent = "COPIED";
    notice("Introduction copied. Paste it into your email when you're ready.");
  } catch (_) {
    $("#draft-body").focus(); $("#draft-body").select();
    notice("Clipboard access is unavailable. Select and copy the subject and introduction manually.");
  }
});
$("#new-session").addEventListener("click", async () => {
  if (state.busy || !confirm("Start a fresh session? Your current tab will switch to an empty profile and conversation.")) return;
  setBusy(true);
  try {state.draftGuidance = null; state.pendingMessage = null; state.session = await request("/api/sessions", "POST"); storeSessionId(state.session.id); render(); notice("New session ready.");}
  catch (error) {notice(error.message, true);} finally {setBusy(false);}
});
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
