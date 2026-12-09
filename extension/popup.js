const status = document.querySelector("#status");

async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id || !tab.url?.startsWith("https://")) throw new Error("Open a secure job page first.");
  return tab;
}

async function analyze() {
  const tab = await activeTab();
  const [{ result }] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => {
      const title = document.querySelector("h1")?.textContent ?? document.title;
      const early = /\b(intern(?:ship)?|graduate|junior|entry[- ]level|trainee|fresher)\b/i.test(title);
      const body = document.body?.innerText.slice(0, 30000) ?? "";
      const fee = /\b(application fee|processing fee|pay to apply)\b/i.test(body);
      return { early, fee };
    },
  });
  status.textContent = [
    result.early ? "Early-career wording found in the title." : "No early-career wording found in the title.",
    result.fee ? "Fee-related wording found. Verify eligibility and fees on the employer’s official site." : "Review the employer’s requirements before applying.",
  ].join(" ");
}

async function fill(event) {
  event.preventDefault();
  const tab = await activeTab();
  const host = new URL(tab.url).hostname;
  const hosts = ["boards.greenhouse.io", "job-boards.greenhouse.io", "jobs.lever.co", "jobs.eu.lever.co"];
  if (!hosts.includes(host)) throw new Error("This form host is unsupported.");
  const values = Object.fromEntries(new FormData(event.currentTarget));
  const [{ result }] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    args: [values, host],
    func: (fields, expectedHost) => {
      if (location.hostname !== expectedHost) return 0;
      const selectors = {
        first: 'form input#first_name, form input[name="first_name"]',
        last: 'form input#last_name, form input[name="last_name"]',
        email: 'form input#email, form input[type="email"][name="email"]',
      };
      let count = 0;
      for (const [key, selector] of Object.entries(selectors)) {
        const input = document.querySelector(selector);
        if (!input || !input.getClientRects().length || input.disabled || input.readOnly || input.value || !fields[key]?.trim()) continue;
        Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, fields[key].trim());
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
        count += 1;
      }
      return count;
    },
  });
  status.textContent = result ? `Filled ${result} existing contact fields. Review the form before submission.` : "No supported empty contact fields were found.";
}

document.querySelector("#analyze").addEventListener("click", () => {
  analyze().catch((error) => { status.textContent = error.message; });
});
document.querySelector("#fill").addEventListener("submit", (event) => {
  fill(event).catch((error) => { status.textContent = error.message; });
});
