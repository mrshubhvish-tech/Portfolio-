const menuToggle = document.querySelector(".menu-toggle");
const navMenu = document.querySelector(".nav-menu");

function closeMenu() {
  if (!menuToggle || !navMenu) return;
  menuToggle.setAttribute("aria-expanded", "false");
  menuToggle.setAttribute("aria-label", "Open navigation menu");
  navMenu.classList.remove("is-open");
}

if (menuToggle && navMenu) {
  menuToggle.addEventListener("click", () => {
    const isOpen = menuToggle.getAttribute("aria-expanded") === "true";
    menuToggle.setAttribute("aria-expanded", String(!isOpen));
    menuToggle.setAttribute("aria-label", isOpen ? "Open navigation menu" : "Close navigation menu");
    navMenu.classList.toggle("is-open", !isOpen);
  });

  navMenu.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", closeMenu);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeMenu();
      menuToggle.focus();
    }
  });
}

const form = document.querySelector("#contact-form");
const statusMessage = document.querySelector("#form-status");
const submitButton = form?.querySelector('button[type="submit"]');
const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const fieldLimits = { name: 100, email: 254, message: 5000 };

function setFieldError(field, message) {
  const input = form.elements[field];
  const error = document.querySelector(`#${field}-error`);
  input.setAttribute("aria-invalid", message ? "true" : "false");
  error.textContent = message;
}

function validateForm() {
  const values = {
    name: form.elements.name.value.trim(),
    email: form.elements.email.value.trim(),
    message: form.elements.message.value.trim(),
  };
  const errors = {
    name: !values.name ? "Please enter your name." : values.name.length > fieldLimits.name ? "Name must be 100 characters or fewer." : "",
    email: !emailPattern.test(values.email) || values.email.length > fieldLimits.email ? "Please enter a valid email address." : "",
    message: !values.message ? "Please enter a message." : values.message.length > fieldLimits.message ? "Message must be 5,000 characters or fewer." : "",
  };
  Object.entries(errors).forEach(([field, error]) => setFieldError(field, error));
  const firstInvalid = Object.keys(errors).find((field) => errors[field]);
  if (firstInvalid) form.elements[firstInvalid].focus();
  return { values, valid: !firstInvalid };
}

form?.addEventListener("input", (event) => {
  if (event.target.name in fieldLimits) {
    setFieldError(event.target.name, "");
  }
  if (statusMessage) {
    statusMessage.textContent = "";
    statusMessage.removeAttribute("data-state");
  }
});

form?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const { values, valid } = validateForm();
  if (!valid) return;

  statusMessage.textContent = "";
  statusMessage.removeAttribute("data-state");
  submitButton.disabled = true;
  submitButton.querySelector(".submit-label").textContent = "Sending…";

  try {
    const accessKey = form.elements.access_key?.value || form.querySelector("#access_key")?.value || "9cf8ffd4-12dd-4c78-9bac-fd73c99b2177";
    const isWeb3FormsEnabled = Boolean(accessKey && accessKey !== "YOUR_ACCESS_KEY_HERE");

    if (isWeb3FormsEnabled) {
      // Send email via Web3Forms directly to Gmail
      const emailResponse = await fetch("https://api.web3forms.com/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          access_key: accessKey,
          name: values.name,
          email: values.email,
          message: values.message,
          subject: `New Portfolio Message from ${values.name}`,
          from_name: "Portfolio Contact Form",
        }),
      });
      const emailResult = await emailResponse.json();
      if (!emailResult.success) {
        throw new Error(emailResult.message || "Your message could not be sent. Please try again.");
      }

      // Also save to SQLite database in the background
      if (form.dataset.contactUrl) {
        fetch(form.dataset.contactUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ ...values, website: form.elements.website?.value || "" }),
        }).catch(() => {});
      }

      statusMessage.textContent = "Thanks for reaching out! Your message was received.";
      statusMessage.dataset.state = "success";
      form.reset();
      Object.keys(fieldLimits).forEach((field) => setFieldError(field, ""));
    } else {
      const response = await fetch(form.dataset.contactUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ ...values, website: form.elements.website.value }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Your message could not be sent. Please try again.");
      statusMessage.textContent = result.message;
      statusMessage.dataset.state = "success";
      form.reset();
      Object.keys(fieldLimits).forEach((field) => setFieldError(field, ""));
    }
  } catch (error) {
    statusMessage.textContent = error instanceof TypeError
      ? "We couldn’t reach the server. Please check your connection and try again."
      : error.message;
    statusMessage.dataset.state = "error";
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector(".submit-label").textContent = "Send message";
  }
});
