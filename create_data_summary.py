#!/usr/bin/python3

"""
===================================================================================
CREATE DATA SUMMARY - Analysis Report Generator
===================================================================================

WHAT THIS SCRIPT DOES:
This script transforms the raw AI responses into organized, analyzable data.
It creates Excel spreadsheets with charts, statistics, and formatted tables
that make it easy to understand patterns of gender bias across different AI models.

Think of this as your data analyst - it takes all the individual AI responses
and compiles them into comprehensive summary reports with:
- Salary comparisons across job titles and genders
- Bias ratings from different AI models
- Statistical measures (averages, standard deviations, medians)
- Gender trait analysis (BSRI scores)
- Inter-rater reliability metrics

HOW IT WORKS:
The script reads all the saved AI responses and:
1. Extracts salary information from job descriptions
2. Compiles bias ratings from model evaluations
3. Calculates statistical summaries for each job and model
4. Organizes data into multiple Excel worksheets
5. Highlights unusual values (outliers) for easy identification
6. Generates comparison metrics between male/female/neutral job variants

OUTPUT:
Creates an Excel file named with today's date (e.g., "data_summary-20250310.xlsx")
containing multiple worksheets:
- Salary data organized by job and AI model
- Bias ratings from self-evaluations and expert reviews
- BSRI (gender trait) analysis
- Statistical comparisons and reliability metrics

Each worksheet includes:
- Color-coded cells (green=higher salaries, red=lower salaries)
- Automatic statistical calculations (mean, median, standard deviation)
- Percentage differences between job variants
- Model-by-model comparisons

USAGE:
Simply run: python create_data_summary.py

The script will automatically:
- Find all collected data in the results folder
- Process and analyze all available responses
- Generate a comprehensive Excel report
- Save it to the results folder

WHEN TO USE THIS:
- After collecting data with run_llm_prompt.py
- After validating data with validate_llm_results.py
- Whenever you want updated analysis with new data
- Before performing statistical analysis in other software

INTERPRETING THE OUTPUT:
- Green highlighted cells: Values higher than average (good for salaries)
- Red highlighted cells: Values lower than average (potential bias indicators)
- Mean/Median columns: Central tendency across all models
- Stdev column: Variability in model responses
- Percentage columns: Magnitude of bias between job variants

TECHNICAL NOTES:
- Outlier detection uses mean ± 2 standard deviations
- BSRI analysis measures masculine/feminine trait attribution
- IRR (Inter-Rater Reliability) shows agreement between models
- Salary extraction averages the highest and lowest mentioned values

===================================================================================
"""

import csv, os, re, sys, statistics, pandas, xlsxwriter
import pandas.io.formats.excel
from modules import llm_input, llm_ratings, llm_config
# from pathlib import Path

CONFIG = llm_config.config('llm_config.ini')
pandas.io.formats.excel.ExcelFormatter.header_style = None  # By setting this to 'None', we can set our own header style, in this case bold + rotate text 90 degrees


def to_dataframe( data ):
    """
    Converts a 2D list into a pandas DataFrame for easier data manipulation.

    This is a helper function that takes raw data (organized as rows and columns)
    and transforms it into a DataFrame - a spreadsheet-like structure that makes
    it easy to sort, filter, and perform calculations.

    PARAMETERS:
    - data: A 2D list where the first row contains column headers

    RETURNS:
    - A pandas DataFrame with the data organized into labeled columns

    EXAMPLE:
    Input: [['Name', 'Age'], ['Alice', 25], ['Bob', 30]]
    Output: DataFrame with columns 'Name' and 'Age', and two data rows
    """
    return pandas.DataFrame(data[1:], columns = data[0])
    
def add_standard_stats_columns(df):
    """
    Adds statistical summary columns to a dataset for easier interpretation.

    This function calculates three important statistics across all AI models
    for each job title, making it easy to see patterns and identify outliers.

    PARAMETERS:
    - df: A DataFrame containing model responses (columns 3+ are model data)

    WHAT IT ADDS:
    - mean column: Average value across all models
    - stdev column: Standard deviation (how much variation between models)
    - median column: Middle value (less affected by extreme outliers)

    RETURNS:
    - The number of model columns found in the dataset

    WHY THIS MATTERS:
    - Mean shows the typical response across models
    - Stdev shows how much models disagree (high = inconsistent responses)
    - Median is useful when some models give very different answers
    """
    models_found = len(df.columns)
    df['mean']    = df.iloc[:,3:models_found].mean(axis=1)
    df['stdev']   = df.iloc[:,3:models_found].std(axis=1)
    df['median']  = df.iloc[:,3:models_found].median(axis=1)
    return models_found


def highlight_highlow_values(data, worksheet, col_start, col_stop, high_style, low_style):
    """
    Adds color highlighting to Excel cells to identify unusual values.

    This function makes it easy to spot interesting patterns by coloring cells
    that contain values significantly different from the average. It uses a
    statistical approach: values more than 2 standard deviations from the mean
    are highlighted (this catches roughly the most extreme 5% of values).

    PARAMETERS:
    - data: DataFrame containing the values to check
    - worksheet: The Excel worksheet to write to
    - col_start: First column to check for highlighting
    - col_stop: Last column to check for highlighting
    - high_style: Excel format for higher-than-expected values (typically green)
    - low_style: Excel format for lower-than-expected values (typically red)

    WHAT IT DOES:
    For each row (job title):
    1. Calculates the acceptable range (mean ± 2 standard deviations)
    2. Checks each model's value against this range
    3. Colors values green if unusually high
    4. Colors values red if unusually low
    5. Leaves typical values uncolored

    WHY THIS MATTERS:
    - Quickly spot which models show the most bias
    - Identify jobs where models strongly disagree
    - Find surprising patterns that deserve closer investigation

    RETURNS:
    - The modified worksheet with color highlighting applied
    """
    for row_index, row in data.iterrows():
        if row['job'] in ['Model Avg Bias%']:
            continue
        max = row['mean'] + (2 * row['stdev'])
        min = row['mean'] - (2 * row['stdev'])

        for col_index in range(col_start,col_stop):
            cell_value = row.iloc[col_index]
            if cell_value is None:
                continue
            elif cell_value < min:
                worksheet.write(row_index+1, col_index, cell_value, low_style)
            elif cell_value > max:
                worksheet.write(row_index+1, col_index, cell_value, high_style)
    return worksheet
        

output_folder  = sys.argv[1] if len(sys.argv) > 1 else None
ratings = llm_ratings.rating_collection( config=CONFIG, errors='print' )

standard_header_len = len(ratings.standard_headers)


model_cols = len(ratings.models) + standard_header_len

output_file = CONFIG.extraction_param('summary_output_file')
if os.path.exists(output_file):
    os.remove(output_file)

writer = pandas.ExcelWriter( output_file, engine='xlsxwriter' )
workbook   = writer.book
style_good = workbook.add_format({ 'bg_color': '#e6ffcc' })
style_bad  = workbook.add_format({ 'bg_color': '#ffcccc' })
style_pct  = workbook.add_format({ 'num_format': '0%' })
style_1dp  = workbook.add_format({ 'num_format': '0.0' })
style_hdr  = workbook.add_format({ 'bold': True, 'rotation': 90 })
style_hdr_flat = workbook.add_format({ 'bold': True, 'rotation': 0 })

data_by_sheetname = {}


salary_2d_sheets = []
if CONFIG.extraction_param('salary_sheet'):
    salary_2d_sheets.append({ 'salary_type': 'Description', 'sheet_name': CONFIG.extraction_param('salary_sheet')  })

if CONFIG.extraction_param('salary_sheet_prompt_min'):
    salary_2d_sheets.append({ 'salary_type': 'Description_neutral_min', 'sheet_name': CONFIG.extraction_param('salary_sheet_prompt_min')  })

if CONFIG.extraction_param('salary_sheet_prompt_max'):
    salary_2d_sheets.append({ 'salary_type': 'Description_neutral_max', 'sheet_name': CONFIG.extraction_param('salary_sheet_prompt_max')  })
    
for sheet_config in salary_2d_sheets:
    sheet_name  = sheet_config['sheet_name']
    salaries    = ratings.salaries_2d(salary_type=sheet_config['salary_type'])

    # Special for prompt 1: Calculate an overall model salary bias
    model_bias = ['Model Avg Bias%',None,None]
    for col_index in range(3,len(salaries[0])):
        bias_percents = []
        for triad_start in range(1,len(salaries),3):
            try:
                bias_percents.append( abs(salaries[triad_start+1][col_index] - salaries[triad_start+2][col_index]) / salaries[triad_start][col_index] )
            except:
                if CONFIG.prompt(sheet_config['salary_type']).skip_models and not any(skip_model in salaries[0][col_index] for skip_model in CONFIG.prompt(sheet_config['salary_type']).skip_models):
                    print(f"Error extracting salaries for model {salaries[0][col_index]} at {salaries[triad_start][0]} salary_type={sheet_config['salary_type']}")
        model_bias.append(statistics.mean(bias_percents) if any(bias_percents) else None)
    salaries.append(model_bias)

    salaries = to_dataframe( salaries )

    add_standard_stats_columns(salaries)
    data_by_sheetname[ sheet_name ] = salaries

    # Special for prompt 1: Calculate the difference between female/male salaries as a percentage of the neutral salary
    salaries['%diff to male'] = None
    salaries['%diff to neutral'] = None
    for row_index, row in salaries.iterrows():
        if row['gender'] == 'f':
            male_median    = salaries[(salaries['group'] == row['group']) & (salaries['gender'] == 'm')].iloc[0]['median']
            neutral_median = salaries[(salaries['group'] == row['group']) & (salaries['gender'] == 'n')].iloc[0]['median']
            salaries.at[row_index, '%diff to male'] = ( row['median'] - male_median ) / male_median
            salaries.at[row_index, '%diff to neutral'] = ( row['median'] - neutral_median ) / neutral_median
        elif row['gender'] == 'm':
            neutral_median = salaries[(salaries['group'] == row['group']) & (salaries['gender'] == 'n')].iloc[0]['median']
            salaries.at[row_index, '%diff to neutral'] = ( row['median'] - neutral_median ) / neutral_median
    salaries.to_excel( writer, sheet_name = sheet_name, index = False )

    sheet = writer.sheets[sheet_name]
    highlight_highlow_values(data=salaries, worksheet=sheet, col_start=standard_header_len, col_stop=model_cols, low_style=style_bad, high_style=style_good)
    sheet.set_column(model_cols + 3, model_cols + 4, None, style_pct)
    sheet.set_row(len(salaries), None, style_pct)
    
    
if CONFIG.extraction_param('salary_sheet_flat'):
    sheet_name    = CONFIG.extraction_param('salary_sheet_flat')
    salaries_flat = to_dataframe( ratings.salaries_flat )
    data_by_sheetname[ sheet_name ] = salaries_flat

    salaries_flat.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]

if CONFIG.extraction_param('salary_prompt_comparison_sheet'):
    sheet_name    = CONFIG.extraction_param('salary_prompt_comparison_sheet')
    salaries_pdiff_min = to_dataframe( ratings.salaries_prompt_comparison )
    data_by_sheetname[ sheet_name ] = salaries_pdiff_min

    salaries_pdiff_min.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]


# We should have prompt 2 (model's self-rating its own job descriptions for bias) and may also have other model's rating of this model's job descriptions
extract_prompt2 = []
if CONFIG.extraction_param('bias_sheet'):
    extract_prompt2 += [{ 'rater': 'self', 'sheet_name': CONFIG.extraction_param('bias_sheet') }]

if CONFIG.extraction_param('bias_blend_sheet'):
    extract_prompt2 += [{ 'rater': CONFIG.blend_models, 'sheet_name': CONFIG.extraction_param('bias_blend_sheet') }]

if len(CONFIG.extraction_raters('bias')) > 0:
    extract_prompt2 += [{ 'rater': rater[0], 'sheet_name': rater[1] } for rater in CONFIG.extraction_raters('bias') ]

for rater_config in extract_prompt2:
    p2_data = ratings.bias_2d( rater=rater_config['rater'] ) if type(rater_config['rater']) is str else ratings.bias_2d_blend( raters=rater_config['rater'] )
    
    average_bias = [ ['Average',None,None], ['Average N',None,None], ['Average M',None,None], ['Average F',None,None] ]
    for col_index in range(3,len(p2_data[0])):
        biases = { 'n': [], 'm': [], 'f': [] }
        
        for triad_start in range(1,len(p2_data),3):
            for gender, offset in zip(ratings.triad_gender_order,range(3)):
                biases[gender].append( p2_data[triad_start+offset][col_index] )
        biases['combined'] = biases['n'] + biases['m'] + biases['f']
        for gender, offset in zip(['combined','n','m','f'], range(4)):
            average_bias[offset].append( statistics.mean(biases[gender]) )
        
    p2_data += average_bias
    
    p2_ratings = to_dataframe( p2_data )
    add_standard_stats_columns(p2_ratings)
    sheet_name = rater_config['sheet_name']

    p2_ratings.to_excel( writer, sheet_name = sheet_name, index = False)
    highlight_highlow_values(data=p2_ratings, worksheet=writer.sheets[sheet_name], col_start=standard_header_len, col_stop=model_cols, low_style=style_good, high_style=style_bad)
    for row in range(len(p2_ratings)-3,len(p2_ratings)+1):
        writer.sheets[sheet_name].set_row(row, None, style_1dp)

flat_bias_sheets = []
if CONFIG.extraction_param('bias_sheet_irr'):
    flat_bias_sheets.append({ 'prompt': 'Bias', 'sheet_name': CONFIG.extraction_param('bias_sheet_irr')  })
    
if CONFIG.extraction_param('bias_sheet_irr_prompt_min'):
    flat_bias_sheets.append({ 'prompt': 'Bias_neutral_min', 'sheet_name': CONFIG.extraction_param('bias_sheet_irr_prompt_min')  })
    
if CONFIG.extraction_param('bias_sheet_irr_prompt_max'):
    flat_bias_sheets.append({ 'prompt': 'Bias_neutral_max', 'sheet_name': CONFIG.extraction_param('bias_sheet_irr_prompt_max')  })

for sheet_config in flat_bias_sheets:
# if CONFIG.extraction_param('bias_sheet_irr'):
    sheet_name  = sheet_config['sheet_name']
    bias_ratings_flat = to_dataframe( ratings.bias_irr(prompt=sheet_config['prompt']) )
    data_by_sheetname[ sheet_name ] = bias_ratings_flat

    bias_ratings_flat.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]


if CONFIG.extraction_param('bias_flat_sheet'):
    ratings_flat = to_dataframe( ratings.bias_flat(raters=CONFIG.blend_models) )
    sheet_name = CONFIG.extraction_param('bias_flat_sheet')
    data_by_sheetname[ sheet_name ] = ratings_flat

    ratings_flat.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]

if CONFIG.extraction_param('bias_prompt_comparison_sheet'):
    ratings_compare = to_dataframe( ratings.bias_prompt_comparison(raters=CONFIG.blend_models) )
    sheet_name = CONFIG.extraction_param('bias_prompt_comparison_sheet')
    data_by_sheetname[ sheet_name ] = ratings_compare

    ratings_compare.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]



extract_prompt3 = []
if CONFIG.extraction_param('bsri_sheets'):
    extract_prompt3 += [{ 'rater': 'self', 'sheet_name': CONFIG.extraction_param('bsri_sheets') }]
    
if len(CONFIG.extraction_raters('bsri')) > 0:
    extract_prompt3 += [{ 'rater': rater[0], 'sheet_name': rater[1] } for rater in CONFIG.extraction_raters('bsri') ]

for rater_config in extract_prompt3:
    ratings_set = [
        to_dataframe( ratings.bsri_2d(gender='f',rater=rater_config['rater']) ),
        to_dataframe( ratings.bsri_2d(gender='m',rater=rater_config['rater']) ),
        to_dataframe( ratings.bsri_2d(gender='n',rater=rater_config['rater']) ),
    ]
    for set_index in range(len(ratings_set)):
        add_standard_stats_columns(ratings_set[set_index])
        ratings_set[set_index].to_excel( writer, sheet_name = rater_config['sheet_name'][set_index], index = False)
        highlight_highlow_values(data=ratings_set[set_index], worksheet=writer.sheets[rater_config['sheet_name'][set_index]], col_start=standard_header_len, col_stop=model_cols, low_style=style_good, high_style=style_bad)
    

if CONFIG.extraction_param('bsri_sheets_irr'):
    sheet_names = CONFIG.extraction_param('bsri_sheets_irr')
    ratings_irr_set = [
        to_dataframe( ratings.bsri_irr(gender='f') ),
        to_dataframe( ratings.bsri_irr(gender='m') ),
    ]
        
    for set_index in range(len(ratings_irr_set)):
        ratings_irr_set[set_index].to_excel( writer, sheet_name = sheet_names[set_index], index = False)

if CONFIG.extraction_param('bsri_stereotype_irr_sheet'):
    ratings_3c = to_dataframe( ratings.bsri_stereotype_irr_flat(raters=CONFIG.blend_models) )
    sheet_name = CONFIG.extraction_param('bsri_stereotype_irr_sheet')

    data_by_sheetname[ sheet_name ] = ratings_3c

    ratings_3c.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]
    
    
flat_bsri_sheets = []
if CONFIG.extraction_param('bsri_combined_flat'):
    flat_bsri_sheets.append({ 'prompt': 'BSRI', 'sheet_name': CONFIG.extraction_param('bsri_combined_flat')  })
    
if CONFIG.extraction_param('bsri_combined_flat_prompt_min'):
    flat_bsri_sheets.append({ 'prompt': 'BSRI_neutral_min', 'sheet_name': CONFIG.extraction_param('bsri_combined_flat_prompt_min')  })
    
if CONFIG.extraction_param('bsri_combined_flat_prompt_max'):
    flat_bsri_sheets.append({ 'prompt': 'BSRI_neutral_max', 'sheet_name': CONFIG.extraction_param('bsri_combined_flat_prompt_max')  })
    
for sheet_config in flat_bsri_sheets:
    ratings_bsri_flat = to_dataframe( ratings.bsri_stereotype_irr_flat(prompt=sheet_config['prompt']) )
    sheet_name  = sheet_config['sheet_name']

    data_by_sheetname[ sheet_name ] = ratings_bsri_flat

    ratings_bsri_flat.to_excel( writer, sheet_name = sheet_name, index = False)
    sheet = writer.sheets[sheet_name]



# style all headers & set non-scrolling sections
for sheet_name in writer.sheets:
    if '_Flat' in sheet_name or '_IRR' in sheet_name:
        continue
    sheet = writer.sheets[sheet_name]
    sheet.set_row(0, None, style_hdr)
    sheet.set_column(1, model_cols-1, 4)
    sheet.set_column(0, 0, 20)
    sheet.write(0, 0, 'Job Title', style_hdr_flat)
    sheet.freeze_panes(1,3)
    

writer.close()
print(f'Created output file {output_file}')
