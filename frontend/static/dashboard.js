// Read financial data provided by Flask.

const summary = JSON.parse(
    document.getElementById("summary-data").textContent
);

const transactions = JSON.parse(
    document.getElementById("transactions-data").textContent
);

const charts = [];

const categoryColors = {
    Salary: "#16a34a",
    Housing: "#2563eb",
    Food: "#f59e0b",
    Transport: "#9333ea",
    Leisure: "#ec4899",
    Other: "#64748b"
};


// Format Israeli currency.

const formatMoney = (value) =>
    new Intl.NumberFormat("en-IL", {
        style: "currency",
        currency: "ILS"
    }).format(value);


// Dark mode.

const themeToggle = document.getElementById("theme-toggle");

function applyTheme(theme) {
    document.documentElement.setAttribute("data-bs-theme", theme);

    themeToggle.textContent =
        theme === "dark" ? "Light mode" : "Dark mode";
}

const savedTheme = localStorage.getItem("budgetbuddy-theme");

applyTheme(savedTheme === "light" ? "light" : "dark");

themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-bs-theme");

    const next = current === "dark" ? "light" : "dark";

    localStorage.setItem("budgetbuddy-theme", next);

    applyTheme(next);
    renderCharts();
});


// Chart helper.

function createChart(id, config) {
    const canvas = document.getElementById(id);

    if (canvas) {
        charts.push(new Chart(canvas, config));
    }
}


// Render all charts.

function renderCharts() {

    const progress = summary.goal > 0
        ? Math.max(0, summary.balance / summary.goal * 100)
        : (summary.balance >= 0 ? 100 : 0);

    document.getElementById("goal-percentage").textContent =
        progress.toFixed(1) + "%";

    if (typeof Chart === "undefined") {
        console.warn("Chart.js could not be loaded.");
        return;
    }

    charts.forEach(chart => chart.destroy());
    charts.length = 0;

    const dark =
        document.documentElement.getAttribute("data-bs-theme") === "dark";

    Chart.defaults.color = dark ? "#cbd5e1" : "#475569";

    Chart.defaults.borderColor = dark ? "#334155" : "#e2e8f0";


    // 1. Expenses pie chart.

    const categories = Object.keys(summary.categories);

    const expenses = Object.values(summary.categories)
        .map(value => value / 100);

    createChart("expense-chart", {
        type: "pie",

        data: {
            labels: categories,

            datasets: [{
                data: expenses,

                backgroundColor: categories.map(
                    category => categoryColors[category] || "#64748b"
                ),

                borderWidth: 0
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom"
                },

                tooltip: {
                    callbacks: {
                        label: context =>
                            context.label + ": " +
                            formatMoney(context.raw)
                    }
                }
            }
        }
    });


    // 2. Income vs expenses bar chart.

    createChart("cashflow-chart", {
        type: "bar",

        data: {
            labels: ["Income", "Expenses"],

            datasets: [{
                label: "Amount (NIS)",

                data: [
                    summary.income / 100,
                    summary.expenses / 100
                ],

                backgroundColor: ["#16a34a", "#dc2626"],
                borderRadius: 10
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                },

                tooltip: {
                    callbacks: {
                        label: context => formatMoney(context.raw)
                    }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,

                    ticks: {
                        callback: value => formatMoney(value)
                    }
                }
            }
        }
    });


    // 3. Savings goal doughnut chart.

    const completed = Math.min(progress, 100);

    createChart("savings-chart", {
        type: "doughnut",

        data: {
            labels: ["Completed", "Remaining"],

            datasets: [{
                data: [completed, 100 - completed],

                backgroundColor: [
                    "#16a34a",
                    dark ? "#334155" : "#e2e8f0"
                ],

                borderWidth: 0
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "78%",

            plugins: {
                legend: {
                    position: "bottom"
                },

                tooltip: {
                    callbacks: {
                        label: context =>
                            context.label + ": " +
                            Number(context.raw).toFixed(1) + "%"
                    }
                }
            }
        }
    });


    // 4. Monthly cumulative balance.

    const dailyTotals = {};

    transactions
        .filter(row => row.day.startsWith(summary.month))
        .forEach(row => {

            const amount = row.kind === "income"
                ? row.amount_agorot
                : -row.amount_agorot;

            dailyTotals[row.day] =
                (dailyTotals[row.day] || 0) + amount;
        });

    const dates = Object.keys(dailyTotals).sort();

    let balance = 0;

    const balances = dates.map(day => {
        balance += dailyTotals[day];
        return balance / 100;
    });

    createChart("balance-chart", {
        type: "line",

        data: {
            labels: dates,

            datasets: [{
                label: "Balance",

                data: balances,

                borderColor: "#2563eb",
                backgroundColor: "rgba(37, 99, 235, 0.12)",

                fill: true,
                tension: 0.3,
                pointRadius: 4
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                },

                tooltip: {
                    callbacks: {
                        label: context => formatMoney(context.raw)
                    }
                }
            },

            scales: {
                y: {
                    ticks: {
                        callback: value => formatMoney(value)
                    }
                }
            }
        }
    });
}


// Edit an existing transaction.

document.querySelectorAll(".edit-button").forEach(button => {

    button.addEventListener("click", () => {

        const row = JSON.parse(button.dataset.row);

        const form = document.getElementById("transaction");

        form.elements.namedItem("id").value = row.id;

        for (const key of ["description", "kind", "category", "day"]) {
            form.elements.namedItem(key).value = row[key];
        }

        form.elements.namedItem("amount").value =
            row.amount_agorot / 100;

        document.getElementById("form-title").textContent =
            "Edit transaction #" + row.id;

        document.getElementById("save-button").textContent =
            "Save changes";

        form.scrollIntoView({
            behavior: "smooth",
            block: "center"
        });
    });
});


// Confirm before deleting a transaction.

document.querySelectorAll(".delete-form").forEach(form => {

    form.addEventListener("submit", event => {

        if (!window.confirm("Delete this transaction?")) {
            event.preventDefault();
        }
    });
});


// Initial dashboard rendering.

renderCharts();