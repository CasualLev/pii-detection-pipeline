# Reflection: PII Detection & Data Quality Pipeline

## 1. Top 5 Data Quality Issues

**Out-of-range income.** Eight records had incomes that couldn't be right: four negative values and four above the $10M limit, the biggest being $48.6M. On their own they look like a handful of bad cells, but they pushed the average income from about $130,600 to $872,600, almost seven times too high, while the median didn't move at all. I emptied and flagged these values instead of trying to correct them. A figure like -$15,292 might just be a sign error, but in a financial dataset a wrong guess is worse than an honest gap, because it quietly flows into credit and risk decisions.

**Duplicate customer IDs.** IDs 31, 57, 61 and 64 each appeared twice. My first instinct was `drop_duplicates()`, but when I looked at the rows they were completely different people: Linda White and Donna Thompson were both customer 31. Dropping them would have deleted real customers. Instead I kept the first ID and gave the second person a new one (221–224), and logged the mapping so the source system can be corrected. Left alone, any join on `customer_id` would have merged two people's accounts.

**Invalid dates.** Date of birth had 16 problems: impossible dates like 2024-02-30, people supposedly born in 1838, birth dates in 2034, and four dates in formats like "March 25, 1972". The four in other formats were easy to convert to YYYY-MM-DD. The other twelve I couldn't fix without inventing a birthday, so they were flagged. For a fintech this matters because age drives eligibility and compliance checks.

**Inconsistent text.** Values like `" active "`, `SUSPENDED`, `"  Mark  "` and `JOSEPH` look harmless, but they break grouping and counting. Counting active customers on the raw data gives 78 instead of 80. One customer failed three separate rules purely because of extra spaces. Trimming and standardising case fixed all of these with no judgement needed.

**Unusable contact details.** Eight phone numbers weren't in XXX-XXX-XXXX format. Four, like `(796) 800-5240`, were real numbers in a different format and were reformatted. The other four (`555-CALL-NOW`, `12345`, `000-000-0000000`) weren't real numbers, so they were flagged. Four emails, such as `not-an-email`, were also invalid. These customers can't be reached for things like fraud alerts until the source data is fixed.

## 2. Risk Assessment

Seven of the ten columns hold PII, and 204 of 220 customers have a complete identity profile: name, email, phone, date of birth and address. Two hundred of those also have income attached. If this file leaked, an attacker would have everything needed for identity theft and very targeted phishing.

Two findings surprised me. First, 212 of the 216 emails contain the customer's name (linda.smith1@...), so masking the name columns alone would protect nobody. Second, date of birth plus ZIP code uniquely identified 100% of customers. Neither field looks dangerous by itself, but together they work like a fingerprint. The good news is that the regex scan found no SSNs or card numbers hidden in any column. Overall I'd rate this dataset as high risk: for a fintech, a breach would mean regulatory penalties, mandatory notification and a serious loss of customer trust.

## 3. Masking Trade-offs: Utility vs Privacy

The masking keeps a few things on purpose: birth year, an income band (I added income banding because Part 2 rated income as highly sensitive), the email domain and the last four digits of the phone number. That means analysts can still look at age groups and income segments, and support staff can still do the "last four digits" check with a customer. Nothing from the original values survived, and re-running the PII scan on the masked file found zero emails and zero phone numbers.

But masking isn't anonymisation. When I tested it, initials plus birth year still singled out 190 of 196 records (97%) in this dataset. Anyone who knows a customer's initials and roughly how old they are could probably find them. Masking the full address also removed all geography, so regional analysis is no longer possible. If the data were going to a wider audience I'd go further: age bands like 30–39 instead of birth year, dropping initials, or keeping only the state. Each of those makes the data safer and less useful, and the right balance depends on who the data is for.

## 4. Validation Strategy

I used Pandera because the schema reads almost like the rules table in the brief, and `lazy=True` lets it report every failure in one run instead of stopping at the first. Two decisions worked well. Validating everything as text meant the same schema could check both the raw and the cleaned files. And sharing the same regex patterns between cleaning and validation meant the two could never disagree about what a valid email is.

The raw data had 96 failures across 88 rows (a 60% pass rate). After cleaning, that dropped to 56 failures (74.5%), and every one of those 56 is a value I deliberately emptied and flagged. I could have reached 100% by deleting rows or filling in fake values, but that would only hide the problems.

The rules do have limits. They can't catch a value that's plausible but wrong, like a birth year typed as 1981 instead of 1980, or an email that's correctly formatted but doesn't exist. I also loosened the "alphabetic only" name rule to allow apostrophes and hyphens, because a strict reading would reject real names like O'Brien.

## 5. Production Operations

The pipeline runs from one command and returns exit code 0 on success and 1 on failure, so it could be scheduled with cron or as an Airflow DAG with one task per step. If any step fails, the run stops, the full error is logged and the report is still written, so it's clear where it broke. Because the raw file is never modified, a failed run can just be run again.

I also added two quality gates that make the pipeline fail on purpose: if any row fails validation without being flagged, or if any PII is detected after masking. A pipeline that "runs without errors" can still publish bad data, and the gates stop that. In production I'd alert the data team on failure, track the pass rate and the number of flagged rows over time, and send flagged records back to whoever owns the source system.

One gap I'd fix: `customers_cleaned.csv` still contains full PII. Here it's in the repository only because the data is synthetic and the file is a deliverable. In a real company it would need restricted access and encryption, and it would never be committed to git.

## 6. Lessons Learned

The biggest lesson was to look before deleting. The duplicate IDs looked like a textbook `drop_duplicates()` case until I actually read the rows. Similarly, the fields that looked least sensitive (date of birth, ZIP code) turned out to be some of the most identifying.

I also learned to separate exploration from production code. I started with plain Python scripts and moved to Jupyter notebooks because they made the analysis easier to read, but I kept anything reusable (config, validator, cleaning, masking) in `src/`. That paid off in Part 6: the pipeline needed almost no new logic and mostly connected functions that were already tested.

Some of the time went into environment issues, like the notebook kernel not using my virtual environment and cells set to the wrong type. Those taught me to always do a Restart & Run All before committing, because a notebook that only works with leftover variables in memory doesn't really work.

With more time, I'd add stronger anonymisation such as k-anonymity checks, validate ZIP codes against real locations, and move the business rules into a config file so they can change without code changes.