#!/usr/bin/python3

"""
===================================================================================
VALIDATE LLM RESULTS - Data Quality Checker
===================================================================================

WHAT THIS SCRIPT DOES:
This script performs quality control on the data collected from AI models.
After running the main data collection script (run_llm_prompt.py), use this
tool to verify that all responses were properly collected and formatted.

Think of this as a proofreader that checks your research data for completeness
and consistency. It will identify any missing responses, formatting errors, or
other data quality issues that need attention.

HOW IT WORKS:
The script automatically loads all saved AI responses and checks:
- Are there missing responses for any job titles?
- Are the responses properly formatted?
- Do the bias ratings contain the expected number of scores?
- Are there any inconsistencies in the data?

When it finds problems, it prints them to the screen so you know exactly
what needs to be fixed.

USAGE:
Simply run: python validate_llm_results.py

The script will scan all result files and print a report of any issues found.
If everything is valid, you'll see minimal output. If there are problems,
you'll see detailed error messages explaining what's wrong.

WHEN TO USE THIS:
- After running run_llm_prompt.py to collect data
- Before running create_data_summary.py to generate analysis
- After making any manual changes to result files
- To diagnose unexpected results in your analysis

WHAT TO DO IF ERRORS ARE FOUND:
- For missing responses: Run run_llm_prompt.py again (it will fill in gaps)
- For formatting errors: Check the corresponding output file in the results folder
- For persistent issues: Review the failure logs in results/prompt1_failures/

===================================================================================
"""

from modules import llm_ratings, llm_config
ratings = llm_ratings.rating_collection( config=llm_config.config('input_data/llm_config.ini'), errors='print' )  
