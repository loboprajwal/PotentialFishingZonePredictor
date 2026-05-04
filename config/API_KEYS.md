# API Keys & Registration Guide

## 1. GBIF (Global Biodiversity Information Facility)
**Free** | Used in: `pipeline/01_fetch_occurrences.py`

Steps:
1. Go to https://www.gbif.org/user/profile
2. Click "Register"
3. Fill name, email, username, password
4. Verify email
5. Add to `config/.env`:
   ```
   GBIF_USER=your_username
   GBIF_PWD=your_password
   GBIF_EMAIL=your@email.com
   ```

## 2. OBIS (Ocean Biodiversity Information System)
**Free, no key needed** | Used in: `pipeline/01_fetch_occurrences.py`

No registration required. The REST API at `https://api.obis.org/v3/` is open.

## 3. iNaturalist
**Free, no key needed** | Used in: `pipeline/01_fetch_occurrences.py`

The public API at `https://api.inaturalist.org/v1/` is open for read-only access.

## 4. Bio-Oracle (ERDDAP)
**Free, no key needed** | Used in: `pipeline/02_fetch_satellite.py`

ERDDAP at `https://erddap.bio-oracle.org/` is open. Your notebook already uses this.

## 5. CMEMS — Copernicus Marine Service
**Free** (for near-real-time SST/Chl) | Used in: `pipeline/02_fetch_satellite.py`

Steps:
1. Go to https://marine.copernicus.eu
2. Click "Register" (top right)
3. Fill in the form (institution = "Research/Student" is fine)
4. Verify email
5. Add to `config/.env`:
   ```
   CMEMS_USER=your_username
   CMEMS_PWD=your_password
   ```
6. Run once after install:
   ```bash
   pip install copernicusmarine
   copernicusmarine login
   # Enter username and password when prompted
   # This stores a token at ~/.copernicusmarine/
   ```

## Summary table

| Service    | Key needed | Registration URL                        | Used for            |
|------------|------------|-----------------------------------------|---------------------|
| GBIF       | Yes        | https://www.gbif.org/user/profile       | Species occurrences |
| OBIS       | No         | —                                       | Species occurrences |
| iNaturalist| No         | —                                       | Species occurrences |
| Bio-Oracle | No         | —                                       | Env. climatology    |
| CMEMS      | Yes        | https://marine.copernicus.eu            | Daily SST/Chl       |

Bio-Oracle + OBIS alone are enough to get the pipeline running without any registration.
GBIF dramatically improves coverage. CMEMS enables real-time daily advisories.
