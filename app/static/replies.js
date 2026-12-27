const list = document.querySelector("#replies");
const status = document.querySelector("#replies-status");

function showReply(reply) {
  const item = document.createElement("li");
  item.className = "list-group-item";
  const name = document.createElement("strong");
  name.textContent = reply.author;
  item.append(name, " " + reply.body);
  list.append(item);
}

async function loadReplies() {
  const response = await fetch(list.dataset.url);
  const replies = await response.json();
  list.replaceChildren();
  replies.forEach(showReply);
  status.textContent = "Replies: " + replies.length + ".";
}

const refresh = document.querySelector("#refresh");
refresh.addEventListener("click", loadReplies);
refresh.hidden = false;

const form = document.querySelector("#reply-form");

async function sendReply(event) {
  event.preventDefault();
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  status.textContent = "Sending...";
  try {
    const response = await fetch(form.action, {
      method: "POST",
      headers: {"Accept": "application/json"},
      body: new FormData(form),
    });
    if (response.redirected) {
      status.textContent = "You are not signed in any more. Your reply was not sent.";
      return;
    }
    const data = await response.json();
    if (response.ok) {
      showReply(data);
      form.reset();
      status.textContent = "Your reply is on the notice.";
    } else {
      status.textContent = Object.values(data.errors).flat().join(" ");
    }
  } catch (error) {
    status.textContent = "The server did not answer. Your reply was not sent.";
  } finally {
    button.disabled = false;
  }
}

if (form) {
  form.addEventListener("submit", sendReply);
}
