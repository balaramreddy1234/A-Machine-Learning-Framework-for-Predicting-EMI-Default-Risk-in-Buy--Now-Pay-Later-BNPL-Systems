const authState = {
  login: false,
  register: false,
  logout: false
};

function setButtonLoading(button, loading, label) {
  if (!button) return;
  if (!button.dataset.originalText) {
    button.dataset.originalText = button.textContent.trim();
  }

  if (loading) {
    button.disabled = true;
    button.classList.add('loading');
    button.setAttribute('aria-busy', 'true');
    button.innerHTML = `<span class="spinner" aria-hidden="true"></span>${label}`;
  } else {
    button.disabled = false;
    button.classList.remove('loading');
    button.removeAttribute('aria-busy');
    button.textContent = button.dataset.originalText || label;
  }
}

function showMessage(element, message, type = 'neutral') {
  if (!element) return;
  element.textContent = message;
  element.className = `message visible ${type}`;
}

function hideMessage(element) {
  if (!element) return;
  element.textContent = '';
  element.className = 'message';
}

function showFieldError(input, message) {
  if (!input) return;
  const errorEl = document.getElementById(`${input.id}-error`);
  if (!errorEl) return;
  errorEl.textContent = message;
  errorEl.classList.add('is-visible');
  input.setAttribute('aria-invalid', 'true');
}

function clearFieldError(input) {
  if (!input) return;
  const errorEl = document.getElementById(`${input.id}-error`);
  if (errorEl) {
    errorEl.textContent = '';
    errorEl.classList.remove('is-visible');
  }
  input.removeAttribute('aria-invalid');
}

function normalizeText(value) {
  return value.trim();
}

function validateEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function focusFirstInvalid(inputs) {
  for (const input of inputs) {
    if (input && input.getAttribute('aria-invalid') === 'true') {
      input.focus();
      return;
    }
  }
}

function getPasswordScore(password) {
  let score = 0;
  if (password.length >= 8) score += 1;
  if (/[A-Z]/.test(password)) score += 1;
  if (/[a-z]/.test(password)) score += 1;
  if (/[0-9]/.test(password)) score += 1;
  if (/[!@#$%^&*]/.test(password)) score += 1;
  return score;
}

function getPasswordStrength(password) {
  const score = getPasswordScore(password);
  if (!password) return '';
  if (score <= 2) return 'Weak';
  if (score === 3 || score === 4) return 'Medium';
  return 'Strong';
}

const passwordChecks = [
  { id: 'req-length', test: password => password.length >= 8 },
  { id: 'req-upper', test: password => /[A-Z]/.test(password) },
  { id: 'req-lower', test: password => /[a-z]/.test(password) },
  { id: 'req-number', test: password => /[0-9]/.test(password) },
  { id: 'req-special', test: password => /[!@#$%^&*]/.test(password) }
];

function updatePasswordChecklist(password) {
  const container = document.getElementById('password-rules');
  if (container) {
    container.classList.toggle('visible', password.length > 0);
  }

  passwordChecks.forEach(rule => {
    const row = document.getElementById(rule.id);
    if (!row) return;
    const icon = row.querySelector('.icon');
    const met = rule.test(password);
    row.classList.toggle('met', met);
    if (icon) {
      icon.textContent = met ? '✓' : '✗';
    }
  });
}

function updatePasswordStrength(password) {
  const strengthEl = document.getElementById('password-strength');
  if (!strengthEl) return;
  const strength = getPasswordStrength(password);
  if (!strength) {
    strengthEl.textContent = '';
    strengthEl.className = 'helper-text';
    return;
  }
  strengthEl.textContent = `Strength: ${strength}`;
  strengthEl.className = `helper-text strength ${strength.toLowerCase()}`;
}

function updateConfirmMessage() {
  const password = document.getElementById('password')?.value || '';
  const confirm = document.getElementById('confirm')?.value || '';
  const msgEl = document.getElementById('confirm-msg');
  if (!msgEl) return;

  if (!confirm) {
    msgEl.textContent = '';
    msgEl.className = 'field-error';
    return;
  }

  if (password === confirm) {
    msgEl.textContent = 'Passwords match ✓';
    msgEl.className = 'field-error is-visible success';
  } else {
    msgEl.textContent = 'Passwords do not match ✗';
    msgEl.className = 'field-error is-visible';
  }
}

async function safeJsonResponse(response) {
  try {
    const text = await response.text();
    try {
      return JSON.parse(text);
    } catch {
      return { success: false, message: response.statusText || `Server error (HTTP ${response.status})` };
    }
  } catch (error) {
    return { success: false, message: "Network connection error. Please try again." };
  }
}

async function handleLoginSubmit(event) {
  event.preventDefault();
  if (authState.login) return;

  const emailInput = document.getElementById('email');
  const passwordInput = document.getElementById('password');
  const messageEl = document.getElementById('login-msg');
  const submitButton = document.getElementById('login-submit');

  hideMessage(messageEl);
  clearFieldError(emailInput);
  clearFieldError(passwordInput);

  const email = normalizeText(emailInput.value);
  const password = passwordInput.value;
  const invalidInputs = [];

  if (!email) {
    showFieldError(emailInput, 'Email is required');
    invalidInputs.push(emailInput);
  } else if (!validateEmail(email)) {
    showFieldError(emailInput, 'Please enter a valid email');
    invalidInputs.push(emailInput);
  }

  if (!password) {
    showFieldError(passwordInput, 'Password is required');
    invalidInputs.push(passwordInput);
  }

  if (invalidInputs.length > 0) {
    focusFirstInvalid(invalidInputs);
    return;
  }

  authState.login = true;
  setButtonLoading(submitButton, true, 'Signing in...');
  showMessage(messageEl, 'Signing in...', 'neutral');

  try {
    const response = await fetch('/login', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.toLowerCase(), password })
    });

    const data = await safeJsonResponse(response);
    if (response.ok && data.success) {
      showMessage(messageEl, 'Signed in successfully. Redirecting...', 'success');
      window.location.href = '/pages/dashboard.html';
      return;
    }

    showMessage(messageEl, data.message || data.error || 'Invalid email or password', 'error');
  } catch (error) {
    showMessage(messageEl, 'Unable to sign in. Please try again.', 'error');
  } finally {
    authState.login = false;
    setButtonLoading(submitButton, false, 'Sign in');
  }
}

async function handleRegisterSubmit(event) {
  event.preventDefault();
  if (authState.register) return;

  const nameInput = document.getElementById('name');
  const emailInput = document.getElementById('email');
  const passwordInput = document.getElementById('password');
  const confirmInput = document.getElementById('confirm');
  const messageEl = document.getElementById('register-msg');
  const submitButton = document.getElementById('register-submit');
  const rulesEl = document.getElementById('password-rules');

  hideMessage(messageEl);
  clearFieldError(nameInput);
  clearFieldError(emailInput);
  clearFieldError(passwordInput);
  clearFieldError(confirmInput);

  const name = normalizeText(nameInput.value);
  const email = normalizeText(emailInput.value);
  const password = passwordInput.value;
  const confirmPassword = confirmInput.value;
  const invalidInputs = [];

  if (!name) {
    showFieldError(nameInput, 'Full name is required');
    invalidInputs.push(nameInput);
  }

  if (!email) {
    showFieldError(emailInput, 'Email is required');
    invalidInputs.push(emailInput);
  } else if (!validateEmail(email)) {
    showFieldError(emailInput, 'Please enter a valid email');
    invalidInputs.push(emailInput);
  }

  if (!password) {
    showFieldError(passwordInput, 'Password is required');
    invalidInputs.push(passwordInput);
  }

  const unmetRules = passwordChecks.filter(rule => !rule.test(password));
  if (password && unmetRules.length > 0) {
    showFieldError(passwordInput, 'Password does not meet all requirements');
    invalidInputs.push(passwordInput);
    if (rulesEl) {
      rulesEl.classList.add('visible');
    }
  }

  if (!confirmPassword) {
    showFieldError(confirmInput, 'Please confirm your password');
    invalidInputs.push(confirmInput);
  } else if (password !== confirmPassword) {
    showFieldError(confirmInput, 'Passwords do not match');
    invalidInputs.push(confirmInput);
  }

  if (invalidInputs.length > 0) {
    focusFirstInvalid(invalidInputs);
    updatePasswordChecklist(password);
    updatePasswordStrength(password);
    updateConfirmMessage();
    return;
  }

  authState.register = true;
  setButtonLoading(submitButton, true, 'Creating account...');
  showMessage(messageEl, 'Creating your account...', 'neutral');

  try {
    const response = await fetch('/register', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name,
        email: email.toLowerCase(),
        password,
        confirm_password: confirmPassword
      })
    });

    const data = await safeJsonResponse(response);
    if (response.ok && data.success) {
      showMessage(messageEl, 'Account created successfully. Redirecting...', 'success');
      window.location.href = '/pages/dashboard.html';
      return;
    }

    showMessage(messageEl, data.message || data.error || 'Unable to create account', 'error');
  } catch (error) {
    showMessage(messageEl, 'Unable to create account. Please try again.', 'error');
  } finally {
    authState.register = false;
    setButtonLoading(submitButton, false, 'Create account');
  }
}

function togglePasswordVisibility(toggleButtonId, inputId) {
  const toggleButton = document.getElementById(toggleButtonId);
  const input = document.getElementById(inputId);
  if (!toggleButton || !input) return;

  toggleButton.addEventListener('click', () => {
    const isPassword = input.type === 'password';
    input.type = isPassword ? 'text' : 'password';
    toggleButton.textContent = isPassword ? 'Hide' : 'Show';
    toggleButton.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
  });
}

function redirectIfAuthenticated() {
  fetch('/auth/check', { credentials: 'include' })
    .then(res => res.json())
    .then(data => {
      if (data.logged_in) {
        window.location.href = '/pages/dashboard.html';
      }
    })
    .catch(() => {
      // Keep the login page visible on auth check failure.
    });
}

function protectPage() {
  fetch('/auth/check', { credentials: 'include' })
    .then(res => res.json())
    .then(data => {
      if (!data.logged_in) {
        window.location.href = '/pages/login.html';
      }
    })
    .catch(() => {
      window.location.href = '/pages/login.html';
    });
}

let logoutInProgress = false;

function logout(event) {
  if (logoutInProgress) return;
  logoutInProgress = true;

  if (event && event.preventDefault) {
    event.preventDefault();
  }

  const trigger = event?.currentTarget || document.activeElement;
  const originalText = trigger?.textContent?.trim();
  if (trigger && trigger.tagName) {
    trigger.setAttribute('aria-busy', 'true');
    trigger.textContent = 'Signing out...';
  }

  fetch('/logout', { method: 'POST', credentials: 'include' })
    .then(res => res.json())
    .then(data => {
      window.location.href = '/pages/login.html';
    })
    .catch(() => {
      window.location.href = '/pages/login.html';
    })
    .finally(() => {
      logoutInProgress = false;
      if (trigger && trigger.tagName) {
        trigger.removeAttribute('aria-busy');
        if (originalText) {
          trigger.textContent = originalText;
        }
      }
    });
}

function setupFormInteractions() {
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');

  if (window.shouldRedirectIfAuthenticated) {
    redirectIfAuthenticated();
  }

  if (loginForm) {
    loginForm.addEventListener('submit', handleLoginSubmit);

    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');

    emailInput?.addEventListener('input', () => {
      clearFieldError(emailInput);
      hideMessage(document.getElementById('login-msg'));
    });

    passwordInput?.addEventListener('input', () => {
      clearFieldError(passwordInput);
      hideMessage(document.getElementById('login-msg'));
    });

    togglePasswordVisibility('login-password-toggle', 'password');
  }

  if (registerForm) {
    registerForm.addEventListener('submit', handleRegisterSubmit);

    const nameInput = document.getElementById('name');
    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');
    const confirmInput = document.getElementById('confirm');
    const rulesEl = document.getElementById('password-rules');

    nameInput?.addEventListener('input', () => {
      clearFieldError(nameInput);
      hideMessage(document.getElementById('register-msg'));
    });

    emailInput?.addEventListener('input', () => {
      clearFieldError(emailInput);
      hideMessage(document.getElementById('register-msg'));
    });

    passwordInput?.addEventListener('input', () => {
      clearFieldError(passwordInput);
      hideMessage(document.getElementById('register-msg'));
      updatePasswordChecklist(passwordInput.value);
      updatePasswordStrength(passwordInput.value);
      updateConfirmMessage();
    });

    confirmInput?.addEventListener('input', () => {
      clearFieldError(confirmInput);
      hideMessage(document.getElementById('register-msg'));
      updateConfirmMessage();
    });

    passwordInput?.addEventListener('focus', () => {
      rulesEl?.classList.add('visible');
    });

    passwordInput?.addEventListener('blur', () => {
      if (!passwordInput.value) {
        rulesEl?.classList.remove('visible');
      }
    });

    togglePasswordVisibility('register-password-toggle', 'password');
  }
}

document.addEventListener('DOMContentLoaded', setupFormInteractions);

