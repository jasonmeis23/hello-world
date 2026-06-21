# UCC Data Sources — Construction Equipment Filings

This guide explains how to obtain UCC filing data for each state. The scraper
processes files once you've downloaded them; it cannot create data from nothing.

---

## Summary: Which approach to use?

| Goal | Best path | Estimated cost |
|------|-----------|---------------|
| Quick pilot (1–3 high-activity states) | State bulk data files | $0–$200/state |
| All 50 states, fast | Commercial aggregator | $500–$5,000+ |
| Ongoing monthly refresh | Commercial API subscription | Varies |
| One-time deep dive | National Lien Network or UCC Direct | Per-query or flat fee |

---

## Option A — Commercial Aggregators (Recommended for All-50-States)

These vendors have already normalized data from all US jurisdictions and allow
collateral keyword searching:

| Vendor | Product | Notes |
|--------|---------|-------|
| **Wolters Kluwer / CT Lien Solutions** | UCC Direct | Industry standard; API available |
| **LexisNexis** | CourtLink / Accurint | Broad coverage; per-search pricing |
| **First American** | DataTree | Includes liens + property data |
| **National Lien Network** | lien.com | Equipment-focused; good API |
| **PACER / Bloomberg Law** | UCC searches | Better for legal research |
| **Relsci / ZoomInfo** | Data enrichment | Good for appending contacts |

Request a trial or quote mentioning "construction equipment UCC filings."

---

## Option B — State Bulk Data Files

Download files directly from each state SOS. Once downloaded, point the
scraper at the folder with the appropriate flag.

### Florida ⭐ (easiest, most comprehensive)
- **URL**: https://dos.myflorida.com/sunbiz/forms/uniform-commercial-code/ucc-data-files/
- **Format**: Pipe-delimited flat files (UCC_MASTER.txt, UCC_PARTY.txt, UCC_COLLATERAL.txt)
- **Cost**: Free
- **Update frequency**: Monthly
- **Scraper flag**: `--fl-data-dir ./data/florida`

Steps:
1. Go to the URL above
2. Download the current ZIP archive
3. Extract to `./data/florida/`
4. Run: `python -m ucc_scraper --fl-data-dir ./data/florida --output fl_filings.csv`

### Texas ⭐
- **URL**: https://www.sos.state.tx.us/corp/dataservices.shtml
- **Format**: XML or pipe-delimited (subscription)
- **Cost**: ~$35/month for full UCC data subscription
- **Scraper flag**: `--tx-data-dir ./data/texas`

### Illinois ⭐
- **URL**: https://www.cyberdriveillinois.com/departments/business_services/ucc_division/data_files.html
- **Format**: Tab-delimited (uccmstr.txt, uccparty.txt, ucccollt.txt)
- **Cost**: $250 one-time for full file; $100/month updates
- **Scraper flag**: `--il-data-dir ./data/illinois`

### Georgia
- **URL**: https://ecorp.sos.ga.gov/Account/BulkDataSales
- **Format**: CSV/pipe-delimited
- **Cost**: ~$100
- **Scraper flag**: `--bulk-file ./data/ga_ucc.csv --bulk-state GA`

### North Carolina
- **URL**: https://www.sosnc.gov/divisions/ucc/ucc_data_products
- **Format**: Flat file
- **Cost**: ~$75
- **Scraper flag**: `--bulk-file ./data/nc_ucc.txt --bulk-state NC`

### New York
- **URL**: https://appext20.dos.ny.gov/ucc_public/
- **Cost**: $0 for individual searches; bulk file available on request from DOS
- **Contact**: (518) 474-4752
- **Scraper flag**: `--bulk-file ./data/ny_ucc.csv --bulk-state NY`

### Arizona
- **URL**: https://azsos.gov/business-services/ucc
- Bulk data available via records request
- **Scraper flag**: `--bulk-file ./data/az_ucc.txt --bulk-state AZ`

### Colorado
- **URL**: https://www.sos.state.co.us/pubs/business/UCC/ucchome.html
- Bulk data available on request
- **Scraper flag**: `--bulk-file ./data/co_ucc.txt --bulk-state CO`

### Nevada
- **URL**: https://esos.nv.gov/UCCSearch/
- Bulk data available via Nevada SOS records request
- **Scraper flag**: `--bulk-file ./data/nv_ucc.txt --bulk-state NV`

### Missouri
- **URL**: https://bsd.sos.mo.gov/UCC/
- **Format**: Pipe-delimited flat files (UCC_MASTER, UCC_PARTY, UCC_COLLATERAL) — auto-detected by scraper
- **Cost**: ~$50–$150 one-time (contact SOS to confirm)
- **How to request**:
  - Phone: (573) 751-4936
  - Email: corporations@sos.mo.gov
  - Address: 600 W. Main Street, Room 322, Jefferson City, MO 65101
  - Ask for a "UCC data extract" with master, party, and collateral records
- **Note**: Online portal only supports debtor-name search; collateral keyword filtering requires the bulk file
- **Scraper flag**: `--mo-data-dir ./data/missouri`

### Pennsylvania
- **URL**: https://www.corporations.pa.gov/search/corpsearch
- Bulk files available via Pennsylvania DOS
- **Scraper flag**: `--bulk-file ./data/pa_ucc.txt --bulk-state PA`

---

## All 50 States Reference

| State | SOS UCC Search URL | Bulk Data? |
|-------|--------------------|------------|
| AL | https://sos.alabama.gov/business-entities/ucc | On request |
| AK | https://www.commerce.alaska.gov/web/cbpl/UCCFiling.aspx | On request |
| AZ | https://azsos.gov/business-services/ucc | On request |
| AR | https://www.sos.arkansas.gov/UCC/ | Contact SOS |
| CA | https://businesssearch.sos.ca.gov/ | Contact SOS |
| CO | https://www.sos.state.co.us/pubs/business/UCC/ucchome.html | On request |
| CT | https://www.concord-sots.ct.gov/CONCORD/UCC | On request |
| DC | https://dcra.dc.gov/page/ucc-filings | Contact |
| DE | https://icis.corp.delaware.gov/ecorp/UCCINquiry | On request |
| FL | https://dos.myflorida.com/sunbiz/forms/uniform-commercial-code/ucc-data-files/ | **Free download** |
| GA | https://ecorp.sos.ga.gov/Account/BulkDataSales | $100 |
| HI | https://hbe.ehawaii.gov/documents/search.html | Contact |
| ID | https://sos.idaho.gov/business-services-division/ | Contact |
| IL | https://www.cyberdriveillinois.com/departments/business_services/ucc_division/ | $250 |
| IN | https://inbiz.in.gov/BOS/UCC | Contact |
| IA | https://sos.iowa.gov/business/UCC.html | On request |
| KS | https://www.kssos.org/business/business_org_ucc.aspx | Contact |
| KY | https://sos.ky.gov/bus/ucc/Pages/default.aspx | Contact |
| LA | https://www.sos.la.gov/BusinessServices/UniformCommercialCode | Contact |
| ME | https://www.maine.gov/sos/cec/corp/ucc/ | Contact |
| MD | https://sos.maryland.gov/Pages/UCC.aspx | Contact |
| MA | https://corp.sec.state.ma.us/CorpWeb/UCC/ | On request |
| MI | https://www.michigan.gov/lara/bureau-list/bcs/ucc | Contact |
| MN | https://mblsportal.sos.state.mn.us/ | Contact |
| MS | https://www.sos.ms.gov/Business-Services/UCC | Contact |
| MO | https://bsd.sos.mo.gov/UCC/ | **$50–$150** — call (573) 751-4936 |
| MT | https://sosmt.gov/business/ucc/ | Contact |
| NE | https://www.nebraska.gov/apps-sos-ucc-search/ | Contact |
| NV | https://esos.nv.gov/UCCSearch/ | On request |
| NH | https://www.sos.nh.gov/business-division/uniform-commercial-code | Contact |
| NJ | https://www.njportal.com/DOS/UCCSearch/ | On request |
| NM | https://portal.sos.state.nm.us/BFS/online/UCC | Contact |
| NY | https://appext20.dos.ny.gov/ucc_public/ | On request |
| NC | https://www.sosnc.gov/divisions/ucc | $75 |
| ND | https://firststop.sos.nd.gov/search/ucc | Contact |
| OH | https://www.ohiosos.gov/businesses/ucc/ | Contact |
| OK | https://www.sos.ok.gov/ucc/default.aspx | Contact |
| OR | https://sos.oregon.gov/business/Pages/ucc.aspx | On request |
| PA | https://www.corporations.pa.gov | On request |
| RI | https://business.sos.ri.gov/corpsearch/ | Contact |
| SC | https://businessfilings.sc.gov/ | Contact |
| SD | https://sdsos.gov/business-services/ucc/ | Contact |
| TN | https://sos.tn.gov/business/ucc | Contact |
| TX | https://www.sos.state.tx.us/ucc/index.shtml | **$35/month** |
| UT | https://secure.utah.gov/ucc-search/ | Contact |
| VT | https://www.ucc.sec.state.vt.us/ | Contact |
| VA | https://scc.virginia.gov/pages/Uniform-Commercial-Code | On request |
| WA | https://www.sos.wa.gov/corps/ucc.aspx | Contact |
| WV | https://apps.wv.gov/SOS/UCCSearch/ | Contact |
| WI | https://www.wdfi.org/fi/lfs/ucc/ | Contact |
| WY | https://wyobiz.wy.gov/Business/FilingSearch.aspx | Contact |

---

## Tips for Filtering Construction Equipment

The scraper uses ~80 collateral keywords (see `ucc_scraper/keywords.py`).
Common patterns in construction equipment UCC collateral descriptions:

- `"2023 Caterpillar 336 Excavator, S/N CAT0336..."`
- `"All John Deere 310 backhoes, whether now owned or hereafter acquired"`
- `"Komatsu PC210LC-11 crawler excavator"`
- `"2 (two) JLG 1350SJP boom lifts"`
- `"All construction equipment, machinery, and tools"`

If you're seeing too many false positives (e.g., generic "all equipment" filings
from non-construction businesses), tighten the keyword list in `keywords.py`.

---

## Suggested Workflow for All 50 States

1. **Start with Florida** (free, well-formatted) to validate your pipeline
2. **Add Texas and Illinois** (bulk subscriptions, high construction volume)
3. **Request bulk files** from GA, NC, NY, PA, OH, AZ, CO (top construction states)
4. **Use GenericBulkScraper** for any state that provides a flat file
5. For states without bulk data, **contract with CT Lien Solutions** or **UCC Direct**
   for a one-time national pull filtered by collateral keyword

A national pull from a commercial vendor typically returns 50,000–200,000
construction equipment UCC-1 filings per 12-month period.
