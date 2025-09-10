import fetch from 'node-fetch';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import randomUseragent from 'random-useragent';

// Replace with your ScraperAPI key
const SCRAPER_API_KEY = '3addfa2ece5f881f33d5adba6cf174d8';
const todaysAuctionsUrl = 'https://www.copart.co.uk/public/data/todaysAuctions';
const calendarAuctionsUrl = 'https://www.copart.co.uk/public/data/auctionsCalendarList';
const proxyTodaysUrl = `http://api.scraperapi.com/?api_key=${SCRAPER_API_KEY}&url=${encodeURIComponent(todaysAuctionsUrl)}`;
const proxyCalendarUrl = `http://api.scraperapi.com/?api_key=${SCRAPER_API_KEY}&url=${encodeURIComponent(calendarAuctionsUrl)}`;

// Convert import.meta.url to a file path
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const headers = {
  'User-Agent': randomUseragent.getRandom(),
  'Accept': 'application/json',
};

// Get current date and time in CET (GMT+1)
const now = new Date();
const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
const currentTimeCET = now.getTime();
const currentHourMin = (now.getHours() * 100) + now.getMinutes();

console.log('🔍 Fetching Copart UK auction data...');

// 🔧 Dossier de sortie
const OUTPUT_DIR = path.join(__dirname, 'data');

function normalizeTime(timeStr) {
  const timeNum = parseInt(timeStr.replace(/:/g, '').replace(' CDT', '').replace(' CET', '').replace(' AM', '').replace(' PM', '') || '0000');
  const adjustedTime = (timeNum + 600) % 2400; // Convert CDT to CET (6-hour shift)
  const hours = String(Math.floor(adjustedTime / 100)).padStart(2, '0');
  const mins = String(adjustedTime % 100).padStart(2, '0');
  const period = adjustedTime < 1200 ? 'AM' : 'PM';
  return `${hours}:${mins} ${period} CET`;
}

// Parse time to minutes since midnight CET
function parseTimeToMinutes(timeStr) {
  const [time, period] = timeStr.split(' ');
  const [hours, mins] = time.split(':').map(Number);
  const totalHours = period === 'PM' && hours !== 12 ? hours + 12 : hours === 12 && period === 'AM' ? 0 : hours;
  return (totalHours * 60) + mins;
}

// Get current time in minutes since midnight CET
function getCurrentMinutes() {
  return (now.getHours() * 60) + now.getMinutes();
}

// Function to determine if an auction is live based on sale time with grace period
function isSaleLive(saleTimeStr) {
  if (!saleTimeStr) {
    console.warn('Missing saleTimeStr, setting isLive to false');
    return false;
  }
  const saleMinutes = parseTimeToMinutes(saleTimeStr);
  const currentMinutes = getCurrentMinutes();
  const gracePeriod = 60; // 30-minutes grace period to match site behavior
  console.log(`Comparing saleTime: ${saleTimeStr} (${saleMinutes} mins) with current: ${currentMinutes} mins, grace: ${gracePeriod} mins`);
  return currentMinutes >= saleMinutes - gracePeriod;
}

async function fetchAuctions() {
  try {
    // Fetch today's auctions
    const todaysResponse = await fetch(proxyTodaysUrl, { headers });
    if (!todaysResponse.ok) throw new Error(`HTTP Error (todaysAuctions): ${todaysResponse.status}`);
    const todaysData = await todaysResponse.json();

    // Group today's sales (both liveSales and laterSales) by saleName, auctionDate, and startTime
    const todaysSalesMap = new Map();
    const salesArrays = [
      ...(todaysData?.data?.saleList?.liveSales || []),
      ...(todaysData?.data?.saleList?.laterSales || [])
    ].filter(
      sale => sale.salePlatform === 'COPART_UK' && sale.auctionDate?.date >= todayStart
    );

    salesArrays.forEach(sale => {
      const normalizedTime = normalizeTime(sale.startTimeAsString);
      const isLive = isSaleLive(normalizedTime);
      const key = `${sale.saleName}-${sale.auctionDate.date}-${normalizedTime}`;
      const yard = {
        name: sale.yardName,
        number: sale.yardNumber,
        lane: sale.lane,
        laneDesc: sale.laneDesc
      };

      if (todaysSalesMap.has(key)) {
        todaysSalesMap.get(key).yards.push(yard);
      } else {
        todaysSalesMap.set(key, {
          auctionId: sale.auctionId || null,
          saleName: sale.saleName,
          yards: [yard],
          auctionDate: sale.auctionDate,
          startTime: normalizedTime,
          isLive: isLive,
          salePlatform: sale.salePlatform
        });
      }
    });
    const todaysSales = Array.from(todaysSalesMap.values());

    // Fetch calendar auctions (today and future dates) without affecting live status
    const calendarResponse = await fetch(proxyCalendarUrl, { headers });
    if (!calendarResponse.ok) throw new Error(`HTTP Error (auctionsCalendarList): ${calendarResponse.status}`);
    const calendarData = await calendarResponse.json();
    const calendarSales = (calendarData?.data?.saleList || []).filter(
      sale => sale.salePlatform === 'Copart UK' && sale.auctionDate?.date >= todayStart
    ).map(sale => {
      const normalizedTime = normalizeTime(sale.displayTime || sale.startTime);
      return {
        auctionId: sale.auctionId,
        saleName: sale.saleName,
        yards: sale.yards,
        auctionDate: sale.auctionDate,
        startTime: normalizedTime,
        isLive: false,
        salePlatform: sale.salePlatform
      };
    });

    // Combine and deduplicate, prioritizing todaysSales for isLive
    const allAuctions = [
      ...todaysSales,
      ...calendarSales.filter(cs =>
        !todaysSales.some(ts =>
          ts.saleName === cs.saleName &&
          ts.auctionDate.date === cs.auctionDate.date &&
          ts.startTime === cs.startTime
        )
      )
    ].reduce((unique, current) => {
      const key = `${current.saleName}-${current.auctionDate.date}-${current.startTime}`;
      if (!unique.find(item => `${item.saleName}-${item.auctionDate.date}-${item.startTime}` === key)) {
        unique.push(current);
      }
      return unique;
    }, []);

    // Créer le dossier s'il n'existe pas
    if (!fs.existsSync(OUTPUT_DIR)) {
      fs.mkdirSync(OUTPUT_DIR);
    }

    // Sauvegarder dans le dossier spécifié
    const outputFile = path.join(OUTPUT_DIR, 'copart_auctions.json');
    fs.writeFileSync(outputFile, JSON.stringify(allAuctions, null, 2));

    console.log(`Saved ${allAuctions.length} Copart UK auctions to ${outputFile}`);
  } catch (err) {
    console.error('Error fetching auction data:', err.message);
  }
}

fetchAuctions();