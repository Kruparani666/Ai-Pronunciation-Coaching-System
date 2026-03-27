const createLineChart = (ctx, data, label, borderColor) => {
  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        {
          label,
          data: data.scores,
          borderColor,
          backgroundColor: 'rgba(76, 175, 255, 0.2)',
          tension: 0.3,
          fill: true,
          pointRadius: 5,
          pointHoverRadius: 7,
        },
      ],
    },
    options: {
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
        },
      },
      plugins: {
        legend: {
          display: false,
        },
      },
    },
  });
};

document.addEventListener('DOMContentLoaded', () => {
  const practiceCtx = document.getElementById('practiceChart');
  const quizCtx = document.getElementById('quizChart');
  if (practiceCtx && window.practiceChartData) {
    createLineChart(practiceCtx, window.practiceChartData, 'Practice score', '#3f9dff');
  }
  if (quizCtx && window.quizChartData) {
    createLineChart(quizCtx, window.quizChartData, 'Quiz score', '#ff7b54');
  }
});
