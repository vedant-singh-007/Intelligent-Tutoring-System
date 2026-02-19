const askBtn = document.getElementById("ask-btn");
const userQueryInput = document.getElementById("user-query");
const loadingIndicator = document.getElementById("loading");
const quizSection = document.getElementById("quiz-section");
const quizContainer = document.getElementById("quiz-container");
const resultSection = document.getElementById("result-section");
const agentLogsSection = document.getElementById("agent-logs");
const logsContainer = document.getElementById("logs-container");
const submitQuizBtn = document.getElementById("submit-quiz-btn");


let currentQuizData = null;
let currentConcept = "";
let currentQuery = "";

askBtn.addEventListener("click", handleQuery);
submitQuizBtn.addEventListener("click", submitQuiz);

async function handleQuery() {
    const query = userQueryInput.value.trim();
    if (!query) return;

    currentQuery = query;

    // Reset UI
    quizSection.classList.add("hidden");
    resultSection.classList.add("hidden");
    agentLogsSection.classList.add("hidden");
    resultSection.innerHTML = "";
    logsContainer.innerHTML = "";

    setLoading(true, "Analyzing question & prerequisites...");

    try {
        const response = await fetch("/api/query", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query })
        });

        const data = await response.json();
        setLoading(false);

        if (data.status === "quiz_required") {
            currentConcept = data.concept_to_test;
            currentQuizData = data.quiz_data;
            renderQuiz(currentConcept, currentQuizData);
        } else if (data.status === "answer") {
            renderFinalAnswer(data.content, data.sources);
            if (data.agent_logs) renderLogs(data.agent_logs);
        } else {
            console.error("Unknown status:", data);
        }

    } catch (e) {
        console.error(e);
        setLoading(false);
        alert("An error occurred. Please try again.");
    }
}

function renderQuiz(concept, quizData) {
    document.getElementById("quiz-concept").textContent = concept;
    quizContainer.innerHTML = "";

    quizData.forEach((q, index) => {
        const item = document.createElement("div");
        item.className = "quiz-item";
        item.innerHTML = `
            <div class="question-text">Q${index + 1}: ${q.question}</div>
            <div class="options-group" id="q-${index}-options">
                ${q.options.map((opt, optIndex) => `
                    <label class="option-label">
                        <input type="radio" name="q-${index}" value="${optIndex}">
                        <span>${opt}</span>
                    </label>
                `).join('')}
            </div>
            <div id="feedback-${index}" class="feedback-box hidden"></div>
        `;
        quizContainer.appendChild(item);
    });

    quizSection.classList.remove("hidden");
    // Scroll to quiz
    quizSection.scrollIntoView({ behavior: 'smooth' });
}

async function submitQuiz() {
    // Collect answers
    const answers = [];
    let allAnswered = true;

    if (!currentQuizData) return;

    for (let i = 0; i < currentQuizData.length; i++) {
        const selected = document.querySelector(`input[name="q-${i}"]:checked`);
        if (!selected) {
            allAnswered = false;
            break;
        }
        answers.push(parseInt(selected.value));
    }

    if (!allAnswered) {
        alert("Please answer all questions.");
        return;
    }

    setLoading(true, "Evaluating answers...");

    try {
        const response = await fetch("/api/submit_quiz", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                concept: currentConcept,
                answers: answers,
                quiz_data: currentQuizData,
                original_query: currentQuery
            })
        });

        const result = await response.json();
        setLoading(false);

        quizSection.classList.add("hidden");

        if (result.status === "pass") {
            // Render the final answer directly from the submit response
            renderFinalAnswer(result.content, result.sources);
            if (result.agent_logs) renderLogs(result.agent_logs);

        } else {
            // Show Feedback (RAG based)
            renderFailure(result);
        }

    } catch (e) {
        console.error(e);
        setLoading(false);
    }
}


function renderFailure(data) {
    resultSection.classList.remove("hidden");

    // Clear previous
    resultSection.innerHTML = "";

    const header = document.createElement("div");
    header.innerHTML = `<h2 style="color: var(--error)">Assessment Failed</h2>`;
    resultSection.appendChild(header);

    // Show detailed feedback for wrong answers
    if (data.feedback) {
        data.feedback.forEach(f => {
            if (f.status === "wrong") {
                const fbDiv = document.createElement("div");
                fbDiv.className = "error-box";
                fbDiv.style.marginBottom = "10px";
                fbDiv.innerHTML = `
                    <strong>Question ${f.question_index + 1} Incorrect</strong><br>
                    Correct Answer: ${f.correct_option}<br>
                    Reason: ${f.explanation}
                `;
                resultSection.appendChild(fbDiv);
            }
        });
    }

    const recDiv = document.createElement("div");
    recDiv.className = "recommendation-card";

    // Convert markdown (basic)
    let safeRec = data.recommendation.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    safeRec = safeRec.replace(/\n/g, '<br>');

    recDiv.innerHTML = `
        <h3>Study Recommendation</h3>
        <div>${safeRec}</div>
    `;

    if (data.pdf_url) {
        const link = document.createElement("a");
        link.href = data.pdf_url;
        link.target = "_blank";
        link.className = "pdf-link";
        link.innerHTML = `📄 Open PDF (Page ${data.page})`;
        recDiv.appendChild(link);
    }

    resultSection.appendChild(recDiv);
    resultSection.scrollIntoView({ behavior: 'smooth' });
}

function renderFinalAnswer(content, sources) {
    resultSection.classList.remove("hidden");

    // Basic Markdown parsing for content
    let htmlContent = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/### (.*?)\n/g, '<h3>$1</h3>')
        .replace(/\n/g, '<br>');

    let sourceHtml = "";
    if (sources && sources.length > 0) {
        sourceHtml = `
            <div style="margin-top: 20px; padding-top: 10px; border-top: 1px solid var(--border);">
                <small style="color: var(--text-muted)">Sources:</small>
                <ul style="color: var(--text-muted); padding-left: 20px;">
                    ${sources.map(s => `<li>${s}</li>`).join('')}
                </ul>
            </div>
        `;
    }

    resultSection.innerHTML = `
        <h2 style="color: var(--success)">Answer</h2>
        <div class="final-answer">${htmlContent}</div>
        ${sourceHtml}
    `;

    agentLogsSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: 'smooth' });
}

function renderLogs(logs) {
    logsContainer.innerHTML = "";
    logs.forEach(log => {
        const item = document.createElement("div");
        item.className = `log-item log-${log.type}`;

        let content = log.content;
        if (log.type === "code" || log.type === "output") {
            content = `<pre>${content}</pre>`;
        }

        item.innerHTML = `
            <div class="log-type">[${log.type.toUpperCase()}]</div>
            <div class="log-content">${content}</div>
        `;
        logsContainer.appendChild(item);
    });
}


function setLoading(isLoading, message = "Loading...") {
    if (isLoading) {
        loadingIndicator.textContent = message;
        loadingIndicator.classList.remove("hidden");
        askBtn.disabled = true;
    } else {
        loadingIndicator.classList.add("hidden");
        askBtn.disabled = false;
    }
}

