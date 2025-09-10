import fetch from 'node-fetch';
import fs from 'fs';
import path from 'path';
import randomUseragent from 'random-useragent';
import { fileURLToPath } from 'url';

// Convert import.meta.url to a file path
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export const yardCityMapping = {
    401: "Sandy",
    422: 'Belfast',
    425: 'Corby',
    409: 'Peterlee',
    408: 'Wisbech',
    415: 'Bristol',
    424: 'East Kilbride',
    407: 'Rochford',
    428: 'St Helens',
    419: 'Wolverhampton',
    405: 'Chester',
    423: 'Gloucester',
    402: 'Sandtoft',
    404: 'Westbury',
    410: 'York',
    416: 'Colchester',
    421: 'Newbury',
    403: 'Sandwich',
    412: 'Whitburn',
    418: 'Sheffield',
    873: 'Heavy Equipment',
    440: 'CASTLEDERMOT - Ireland'
};

// 🔧 Dossier de sortie
const OUTPUT_DIR = path.join(__dirname, 'data');

function randomDelay(min = 7000, max = 20000) {
    return new Promise(resolve => setTimeout(resolve, Math.floor(Math.random() * (max - min + 1)) + min));
}

async function fetchWithRetry(url, options, retries = 3, event) {
    for (let i = 0; i <= retries; i++) {
        try {
            const res = await fetch(url, options);
            if (!res.ok) throw new Error(`HTTP Error: ${res.status}`);
            return await res.json();
        } catch (error) {
            console.error(`Attempt ${i + 1} failed: ${error.message}`);
            event.sender.send('progress-update', `Attempt ${i + 1} failed. Retrying... (${i + 2}/${retries + 1})`);

            if (i < retries) {
                await randomDelay(10000, 20000);
                console.log(`Retrying... (${i + 2}/${retries + 1})`);
            } else {
                event.sender.send('progress-update', `Failed after ${retries + 1} attempts: ${error.message}`);
                throw new Error(`Failed after ${retries + 1} attempts: ${error.message}`);
            }
        }
    }
}

async function getCopartData(yardNumber, date, event, page = 0, allCars = []) {
    try {
        await randomDelay(10000, 20000);
        const targetUrl = "https://www.copart.co.uk/public/lots/search-results";
        const url = `http://api.scraperapi.com/?api_key=3addfa2ece5f881f33d5adba6cf174d8&country_code=gb&url=${encodeURIComponent(targetUrl)}`;
        const options = {
            headers: {
                "User-Agent": randomUseragent.getRandom(),
                "accept": "application/json, text/plain, */*",
                "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8",
                "content-type": "application/json",
                "Referer": `https://www.copart.co.uk/saleListResult/${yardNumber}/${date}`,
                "Origin": "https://www.copart.co.uk",
                "Connection": "keep-alive",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Dest": "empty",
            },
            body: JSON.stringify({
                "query": ["*"],
                "filter": {
                    "MISC": [
                        `auction_host_id:${yardNumber}`,
                        `auction_date_utc:["${date}T00:00:00Z" TO "${date}T23:59:59Z"]`,
                        "auction_date_type:F"
                    ]
                },
                "sort": ["auction_date_type desc", "auction_date_utc asc"],
                "page": page,
                "size": 20,
                "watchListOnly": false,
                "freeFormSearch": false,
                "hideImages": false,
                "defaultSort": false,
                "specificRowProvided": false
            }),
            method: "POST"
        };
        const response = await fetchWithRetry(url, options, 3, event);

        const { totalElements } = response.data.results;
        const { page: currentPage, size } = response.data.query;

        console.log(`Fetching Page: ${currentPage}, Size: ${size}`);

        const cars = response.data.results.content;
        allCars = allCars.concat(cars.map(car => {
            const yardCity = yardCityMapping[yardNumber] || 'unknown-city';
            const lotNumber = car.ln;
            const ldu = car.ldu;
            const listingUrl = `https://www.copart.co.uk/lot/${lotNumber}/${ldu}`;

            return {
                lotNumber: car.ln,
                category: car.td,
                make: car.mkn,
                modelGroup : car.lmg,
                model: car.lm,
                manufacturerGroup: car.lmc,
                year: car.lcy,
                VIN: car.fv,
                engineSize: car.egn,
                transmission: car.tsmn,
                estimatedRetailValue: car.la,
                runCondition: car.lcd,
                colour: car.clr,
                bodyStyle : car.bstl,
                drive: car.drv || null,
                fuel: car.ft,
                hasKeys: car.hk,
                odometerReading: car.orr,
                damageDescription: car.dd,
                secondaryDamage: car.sdd,
                bidStatus: car.dynamicLotDetails.bidStatus,
                currentBid: car.dynamicLotDetails.currentBid,
                saleStatus: car.dynamicLotDetails.saleStatus,
                listingUrl,
                imageUrl: car.tims,
            };
        }));

        const cityName = yardCityMapping[yardNumber] || 'UnknownCity';
        const tempFilename = path.join(OUTPUT_DIR, `${yardNumber}_${cityName}_${date}_in_progress.json`);

        const partialOutput = {
            yardNumber,
            date,
            pagination: {
                currentPage,
                totalElements,
                totalPages: Math.ceil(totalElements / size)
            },
            cars: allCars
        };

        // Créer le dossier s'il n'existe pas
        if (!fs.existsSync(OUTPUT_DIR)) {
          fs.mkdirSync(OUTPUT_DIR);
        }
        fs.writeFileSync(tempFilename, JSON.stringify(partialOutput, null, 2));
        console.log(`Incremental save to ${tempFilename}`);

        const totalPages = Math.ceil(totalElements / size);
        if ((currentPage + 1) < Math.ceil(totalElements / size)) {
            await getCopartData(yardNumber, date, event, currentPage + 1, allCars);
        } else {
            if (totalElements > 0) {
                const output = {
                    yardNumber,
                    date,
                    pagination: {
                        currentPage,
                        totalElements,
                        totalPages: Math.ceil(totalElements / size)
                    },
                    cars: allCars
                };
                const filename = path.join(OUTPUT_DIR, `${yardNumber}_${cityName}_${date}_total_vehicles_${totalElements}.json`);
                fs.writeFileSync(filename, JSON.stringify(output, null, 2));

                console.log(`Data saved to ${filename}`);
                event.sender.send('json-created', `JSON file created: ${filename}`);
            } else {
                console.log(`No auction results for yard ${yardNumber} on ${date}`);
                event.sender.send('progress-update', `No auction results for yard ${yardNumber} on ${date}`);
            }
        }
    } catch (error) {
        console.error(`Error: ${error.message}`);
        event.sender.send('progress-update', `Error: ${error.message}`);
    }
}

export default getCopartData;