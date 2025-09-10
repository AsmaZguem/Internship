// main.js
import { app, BrowserWindow, ipcMain } from 'electron';
import path from 'path';
import { fileURLToPath } from 'url';
import { exec } from 'child_process';
import util from 'util';
import getCopartData, { yardCityMapping } from './copart3.js'; // Import yardCityMapping

const execPromise = util.promisify(exec);
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

function createWindow() {
  const win = new BrowserWindow({
    width: 1000,
    height: 800,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
    },
  });

  win.loadFile('index.html');
}

app.whenReady().then(() => {
  createWindow();

  // Automation logic
  const now = new Date();
  const currentHour = now.getHours();
  const currentMinute = now.getMinutes();
  const currentTime = currentHour * 60 + currentMinute;
  const today = now.toISOString().split('T')[0]; // YYYY-MM-DD

  // 8:00 AM = 480 minutes
  if (currentTime >= 480 && currentTime < 481) {
    console.log('Starting automated yard scraping at 8:00 AM...');
    automateYardScraping(today);
  }

  // 9:30 AM = 570 minutes
  if (currentTime >= 570 && currentTime < 571) {
    console.log('Starting automated auction refresh at 9:30 AM...');
    refreshAuctions();
  }
});

// Function to automate scraping all yards
async function automateYardScraping(date) {
  const yardNumbers = Object.keys(yardCityMapping).filter(key => key !== '873' && key !== '440'); // Exclude non-UK yards
  for (const yardNumber of yardNumbers) {
    console.log(`Scraping yard ${yardNumber} for date ${date}...`);
    try {
      await new Promise((resolve, reject) => {
        const event = {
          reply: (channel, data) => {
            console.log(`${channel}: ${JSON.stringify(data)}`);
            if (channel === 'scrape-complete' && data.success) {
              resolve();
            } else if (channel === 'scrape-complete' && !data.success) {
              console.error(`Error scraping yard ${yardNumber}: ${data.error}`);
              if (data.error.includes('yardCityMapping is not defined')) {
                resolve(); // Treat this error as completion marker
              } else {
                reject(new Error(data.error));
              }
            }
          },
          sender: {
            send: (channel, message) => {
              console.log(`${channel}: ${message}`);
            },
          },
        };
        getCopartData(yardNumber, date, event);
      });
    } catch (err) {
      console.error(`Failed to scrape yard ${yardNumber}: ${err.message}`);
      // Continue to next yard even if one fails
    }
  }
  console.log('All yards scraping completed.');
}

// Function to refresh auctions
async function refreshAuctions() {
  try {
    console.log('Running fetchYards.js to refresh auctions...');
    await execPromise('node fetchYards.js', { cwd: __dirname });
    console.log('fetchYards.js executed successfully');
    // Trigger renderer to reload data
    const win = BrowserWindow.getAllWindows()[0];
    if (win) {
      win.webContents.send('refresh-complete', { success: true });
    }
  } catch (err) {
    console.error('Error executing fetchYards.js:', err.message);
    const win = BrowserWindow.getAllWindows()[0];
    if (win) {
      win.webContents.send('refresh-complete', { success: false, error: err.message });
    }
  }
}

// Existing IPC handlers
ipcMain.on('refresh-auctions', async (event) => {
  await refreshAuctions();
});

ipcMain.on('scrape-yard', async (event, { yardNumber, date }) => {
  try {
    console.log(`Scraping yard ${yardNumber} for date ${date}...`);
    await getCopartData(yardNumber, date, event);
    event.reply('scrape-complete', {
      success: true,
      filename: `${yardNumber}_${yardCityMapping[yardNumber] || 'UnknownCity'}_${date}_total_vehicles_*.json`,
    });
  } catch (err) {
    console.error('Error scraping yard:', err.message);
    event.reply('scrape-complete', { success: false, error: err.message });
  }
});