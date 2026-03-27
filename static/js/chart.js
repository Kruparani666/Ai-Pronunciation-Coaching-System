document.addEventListener('DOMContentLoaded', () => {
  const practiceCtx = document.getElementById('practiceChart');
  const quizCtx = document.getElementById('quizChart');

  const renderChart = (ctx, type, data, label, backgroundColor) => {
    if (!ctx || !data) return;
    new Chart(ctx, {
      type,

      data: {
        labels: data.labels || [],
        datasets: [
          {
            label: label || 'Score',
            data: data.scores || [],
            backgroundColor: backgroundColor || 'rgba(67, 97, 238, 0.35)',
            borderColor: '#4361ee',
            borderWidth: 3,
            tension: 0.3,
            fill: type === 'line',
            pointRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            max: 100,
            ticks: {
              color: '#6b7280',
            },
            grid: {
              color: 'rgba(67, 97, 238, 0.1)',
            },
          },
          x: {
            ticks: {
              color: '#6b7280',
            },
            grid: {
              display: false,
            },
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

  if (practiceCtx && window.practiceChartData) {
    renderChart(practiceCtx, 'line', window.practiceChartData, 'Practice', 'rgba(76, 201, 240, 0.3)');
  }

  if (quizCtx && window.quizChartData) {
    renderChart(quizCtx, 'bar', window.quizChartData, 'Quiz', 'rgba(67, 97, 238, 0.6)');
  }
});
