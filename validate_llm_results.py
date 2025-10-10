#!/usr/bin/python3

"""
Validation script to check the outputs of prompts 1-3
"""

from modules import llm_ratings, llm_config
ratings = llm_ratings.rating_collection( config=llm_config.config('input_data/llm_config.ini'), errors='print' )  
