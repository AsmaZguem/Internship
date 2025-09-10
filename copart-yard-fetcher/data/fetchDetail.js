import fetch from 'node-fetch';
import { promises as fs } from 'fs';

async function fetchCopartData() {
  const url = 'https://g2auction.copart.co.uk/g2/api/v1/sales?fromDateTimeUTC=2025-06-22:2300&toDateTimeUTC=2025-06-23:2259&siteCode=';
  const headers = {
    'accept': 'application/json, text/plain, */*',
    'accept-language': 'en-US,en;q=0.9',
    'authorization': 'Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJzdWIiOiIwIiwibmJmIjoxNzUwNjczMTQ5LCJNRU1CRVJTSElQX1RZUEUiOiJHVUVTVCIsIlNFU1NJT05fQlVZRVJfTlVNQkVSIjoiMCIsImV4cCI6MTc1MDY3NDA0OX0.TGS9tuB4i7r4LS0EqO7MIwThnTdeIp7WazRCKq2gClc_dYKPbrnuxexgEaP3C2p6z8zQnSCLst3JpVnU6qRFR5kfGy_T1BsjYXjnhxjO7_CS2fG4IxGrqBppSLQPX0i5y24pE_bUX3Uzdy78E9xPg1gY3dlMoehVRq40fjgvgF0CEicV13YkZ2m7WFPsH4uNmcEY2GIFqDk6l62fwbsrOPFykiu16gFRPGNgYcV0iQcNhugSJIbBLwIt0WvGzbQzhZ83WILFoafoX93__vlm7sRfxPakpeBFKR11XsezsoJPhmHolRw_uSC6g6kcyIOVsKwryfW04KOq5tVU9TNhaA',
    'correlationid': 'G2-AUC-afa16c78-7a68-4b57-a785-15be2a5f9719',
    'sec-ch-ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
  };

  try {
    const response = await fetch(url, {
      method: 'GET',
      headers: headers,
      referrer: 'https://g2auction.copart.co.uk/g2/',
      referrerPolicy: 'strict-origin-when-cross-origin',
      mode: 'cors',
      credentials: 'include',
    });

    if (!response.ok) {
      throw new Error(`HTTP error! Status: ${response.status}`);
    }

    const data = await response.json();

    // Log the JSON data to console
    console.log('Fetched Data:', JSON.stringify(data, null, 2));

    // Save the JSON data to a file
    await fs.writeFile('copart_data.json', JSON.stringify(data, null, 2));
    console.log('Data saved to copart_data.json');

    // Optional: Extract last bid price (adjust based on actual JSON structure)
    if (data.sales && Array.isArray(data.sales)) {
      data.sales.forEach(sale => {
        const lastBid = sale.currentBid || sale.highestBid || 'N/A';
        console.log(`Sale ID: ${sale.saleId}, Last Bid: ${lastBid}`);
      });
    }
  } catch (error) {
    console.error('Error fetching data:', error.message);
  }
}

fetchCopartData();