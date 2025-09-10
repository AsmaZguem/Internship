const fs = require('fs');
const path = require('path');
const { ipcRenderer } = require('electron');

// 🔧 Chemin correct
const OUTPUT_DIR = path.join(__dirname, 'data');
const filePath = path.join(OUTPUT_DIR, 'copart_auctions.json');
const tbody = document.getElementById('auction-table-body');
const refreshBtn = document.getElementById('refresh-btn');

// 🔧 Format la date en DD/MM/YYYY
function formatDate(timestamp) {
  const d = new Date(timestamp);
  return d.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric'
  });
}

// Function to load and render auction data
function loadAuctionData() {
  try {
    const rawData = fs.readFileSync(filePath, 'utf8');
    const data = JSON.parse(rawData);

    if (!Array.isArray(data)) throw new Error('Le contenu JSON n\'est pas un tableau');

    // Clear existing rows
    tbody.innerHTML = '';

    // ✅ Activer le tri
    data.sort((a, b) => {
      const dateA = a.auctionDate?.date || 0;
      const dateB = b.auctionDate?.date || 0;
      return dateA - dateB; // Sort in ascending order by date
    });

    data.forEach(sale => {
      const row = document.createElement('tr');
      const liveStatus = sale.isLive ? 'Yes' : 'No';
      const liveClass = sale.isLive ? 'badge bg-success' : 'badge bg-secondary';
      const yardNumber = sale.yards?.[0]?.number || null;
      const auctionDate = sale.auctionDate?.date ? new Date(sale.auctionDate.date).toISOString().split('T')[0] : null;
      // Get all lane descriptions, filter out undefined, and join with commas
      const lanes = sale.yards?.map(yard => yard.laneDesc).filter(Boolean).join(', ') || '—';
      row.innerHTML = `
        <td>${sale.saleName}</td>
        <td>${sale.yards?.[0]?.name || '—'}</td>
        <td>${lanes}</td>
        <td data-sort="${sale.auctionDate?.date || 0}">
          ${sale.auctionDate?.date ? formatDate(sale.auctionDate.date) : '—'}
        </td>
        <td>${sale.startTime || '—'}</td>
        <td><span class="${liveClass}">${liveStatus}</span></td>
        <td><button class="btn btn-info btn-sm scrape-btn" data-yard="${yardNumber}" data-date="${auctionDate}">Scrape</button></td>
      `;
      tbody.appendChild(row);
    });

    // Add event listeners to scrape buttons
    document.querySelectorAll('.scrape-btn').forEach(button => {
      button.addEventListener('click', () => {
        const yardNumber = button.getAttribute('data-yard');
        const date = button.getAttribute('data-date');
        if (yardNumber && date) {
          button.disabled = true;
          button.textContent = 'Scraping...';
          ipcRenderer.send('scrape-yard', { yardNumber, date });
        } else {
          alert('Invalid yard or date data');
        }
      });
    });
  } catch (err) {
    console.error('Erreur lecture JSON :', err.message);
    alert(`Erreur lors du chargement des données : ${err.message}`);
  }
}

// Initial load
loadAuctionData();

// Handle refresh button click
refreshBtn.addEventListener('click', () => {
  refreshBtn.disabled = true;
  refreshBtn.textContent = 'Refreshing...';
  ipcRenderer.send('refresh-auctions');
});

// Handle refresh completion
ipcRenderer.on('refresh-complete', (event, { success, error }) => {
  refreshBtn.disabled = false;
  refreshBtn.textContent = 'Refresh Auctions';
  if (success) {
    loadAuctionData();
    alert('Auctions refreshed successfully!');
  } else {
    alert(`Failed to refresh auctions: ${error}`);
  }
});

// Handle scrape completion
ipcRenderer.on('scrape-complete', (event, { success, error, filename }) => {
  document.querySelectorAll('.scrape-btn').forEach(button => {
    button.disabled = false;
    button.textContent = 'Scrape';
  });
  if (success) {
    alert(`Scraping complete! File saved: ${filename}`);
  } else {
    alert(`Scraping failed: ${error}`);
  }
});

// Handle progress updates
ipcRenderer.on('progress-update', (event, message) => {
  alert(message); // Simple alert for now, can be replaced with a progress bar
});