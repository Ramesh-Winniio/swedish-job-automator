# Swedish Job Search Automator 🚀

**Author:** Ramesh Krishnan  

## What is this?
An open-source Robotic Process Automation (RPA) tool built with Python and Playwright. It automates the monthly task of logging your job application history into the national Swedish employment portal. 

## Why?
For active job seekers, reporting monthly applications is a tedious, manual chore. This tool bridges the gap between your personal job-tracking spreadsheet and the national employment portal. It securely reads your local CSV, intelligently cross-references existing entries on the screen to prevent duplicates, and safely logs your new job applications—turning an hour of data entry into a one-minute, error-free process.

## Ethical & Secure Automation
* **No Security Bypasses:** This script does not bypass authentication. The user must manually log in using their secure mobile ID before the script can execute.
* **Human-like Interaction:** Built using Playwright's accessibility locators, it types and clicks exactly like a human would, including natural typing delays and pauses.
* **Smart Pre-checks:** It reads the current state of the web page to ensure it never submits duplicate data.

## Prerequisites
* Python 3.x
* Playwright (`pip install playwright` followed by `playwright install`)
* A standard `jobs.csv` file formatted with your application data.

## How to run
1. Format your applied jobs into `jobs.csv`.
2. Run `python test.py` in your terminal.
3. Authenticate your session manually in the browser window that opens.
4. Press `ENTER` in the terminal to begin the automated data entry.