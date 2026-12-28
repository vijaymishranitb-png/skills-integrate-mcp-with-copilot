document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupContainer = document.getElementById("signup-container");
  const messageDiv = document.getElementById("message");
  const loginToggle = document.getElementById("login-toggle");
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const teacherStatus = document.getElementById("teacher-status");
  const logoutButton = document.getElementById("logout-button");
  let isTeacher = false;

  function updateAuthenticationUI(username) {
    isTeacher = Boolean(username);
    signupContainer.classList.toggle("hidden", !isTeacher);
    loginToggle.classList.toggle("hidden", isTeacher);
    teacherStatus.classList.toggle("hidden", !isTeacher);
    logoutButton.classList.toggle("hidden", !isTeacher);
    teacherStatus.textContent = isTeacher ? `Signed in as ${username}` : "";
    loginForm.classList.add("hidden");
  }

  function displayMessage(element, text, isError) {
    element.textContent = text;
    element.className = isError ? "error" : "success";
    setTimeout(() => element.classList.add("hidden"), 5000);
  }

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) {
        throw new Error("Failed to load activities");
      }
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";
      activitySelect.innerHTML = '<option value="">-- Select an activity --</option>';

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft =
          details.max_participants - details.participants.length;

        // Create participants HTML with delete icons instead of bullet points
        const participantsHTML =
          details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map(
                    (email) => `<li>
                      <span class="participant-email">${email}</span>
                      ${
                        isTeacher
                          ? `<button class="delete-btn" data-activity="${name}" data-email="${email}" aria-label="Unregister ${email}">Unregister</button>`
                          : ""
                      }
                    </li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
        }
      );

      const result = await response.json();

      if (response.ok) {
        displayMessage(messageDiv, result.message, false);

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        displayMessage(messageDiv, result.detail || "An error occurred", true);
      }

      if (response.status === 401) {
        updateAuthenticationUI("");
      }
    } catch (error) {
      messageDiv.textContent = "Failed to unregister. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error unregistering:", error);
    }
  }

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = document.getElementById("activity").value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
        }
      );

      const result = await response.json();

      if (response.ok) {
        displayMessage(messageDiv, result.message, false);
        signupForm.reset();

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        displayMessage(messageDiv, result.detail || "An error occurred", true);
      }

      if (response.status === 401) {
        updateAuthenticationUI("");
      }
    } catch (error) {
      messageDiv.textContent = "Failed to sign up. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error signing up:", error);
    }
  });

  loginToggle.addEventListener("click", () => {
    loginForm.classList.toggle("hidden");
    loginMessage.classList.add("hidden");
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(loginForm);
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: formData.get("username"),
          password: formData.get("password"),
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        displayMessage(loginMessage, result.detail || "Unable to sign in.", true);
        return;
      }
      updateAuthenticationUI(result.username);
      loginForm.reset();
      await fetchActivities();
    } catch (error) {
      displayMessage(loginMessage, "Unable to sign in. Please try again.", true);
      console.error("Error signing in:", error);
    }
  });

  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/auth/logout", { method: "POST" });
      const result = await response.json();
      if (!response.ok) {
        displayMessage(messageDiv, result.detail || "Unable to log out.", true);
        return;
      }
      updateAuthenticationUI("");
      await fetchActivities();
    } catch (error) {
      displayMessage(messageDiv, "Unable to log out. Please try again.", true);
      console.error("Error signing out:", error);
    }
  });

  // Initialize app
  fetch("/auth/me")
    .then((response) => response.json())
    .then((result) => {
      updateAuthenticationUI(result.authenticated ? result.username : "");
      return fetchActivities();
    })
    .catch((error) => {
      updateAuthenticationUI("");
      console.error("Error checking teacher session:", error);
      return fetchActivities();
    });
});
