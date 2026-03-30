# ========================================================================
# BIG DATA ANALYSIS
# Author  : Arnab Mukherjee
# Purpose : Automate monthly analysis of multi-country learning data
# ========================================================================

import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
from datetime import datetime
import os

# -------------------------- STEP 1: READ INPUT FILE ----------------------

# Path to your monthly multi-country CSV file
file_path = "YOUR_FILE.csv"  # Replace with your file path

# Read the CSV file
df = pd.read_csv(file_path)

print(f"\n✅ Data loaded successfully with {df.shape[0]} rows and {df.shape[1]} columns.\n")

# -------------------------- STEP 2: DATA CLEANING ------------------------

# Convert date columns to datetime format safely and standardize to MM/DD/YYYY
date_columns = ['Completion Date', 'User Activity Start Date']
for col in date_columns:
    if col in df.columns:
        # Parse to datetime (handles mixed formats)
        df[col] = pd.to_datetime(df[col], format="%m%d%Y", errors='coerce')
        
        # Reformat valid dates to MM/DD/YYYY string format
        df[col] = df[col].dt.strftime('%m/%d/%Y')

# Handle missing values for numeric columns
numeric_cols = ['Learning Hrs', 'Score', 'Completion Percentage', 'Verified Completions']
for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

# Fill missing categorical data with placeholders
categorical_cols = ['Country', 'Provider', 'Learning Partner', 'SBU LABEL', 'BU LABEL']
for col in categorical_cols:
    if col in df.columns:
        df[col] = df[col].fillna('Unknown')

# -------------------------- STEP 3: DATA DERIVATIONS ---------------------

# Create KPIs at country level
country_summary = df.groupby('Country').agg({
    'Employee ID': 'nunique',
    'Learning Hrs': 'sum',
    'Verified Completions': 'sum',
    'Completion Percentage': 'mean'
}).reset_index()

# ==========================================================
# EXTENDED DERIVATIONS FOR BUSINESS INSIGHTS
# ==========================================================

# --- Multi-level Drilldowns ---
# Country → SBU → BU
if {'Country', 'SBU LABEL', 'BU LABEL'}.issubset(df.columns):
    sbu_summary = df.groupby(['Country', 'SBU LABEL', 'BU LABEL']).agg({
        'Employee ID': 'nunique',
        'Learning Hrs': 'sum',
        'Verified Completions': 'sum',
        'Completion Percentage': 'mean'
    }).reset_index()

# Provider → Learning Partner → Country
if {'Provider', 'Learning Partner', 'Country'}.issubset(df.columns):
    provider_summary = df.groupby(['Provider', 'Learning Partner', 'Country']).agg({
        'Learning Hrs': 'sum',
        'Verified Completions': 'sum'
    }).reset_index()

# Monthly trend by Country
if 'Completion Date' in df.columns:
    df['Month'] = pd.to_datetime(df['Completion Date'], errors='coerce').dt.to_period('M').astype(str)
    monthly_country = df.groupby(['Month', 'Country']).agg({
        'Learning Hrs': 'sum',
        'Verified Completions': 'sum'
    }).reset_index()

country_summary.rename(columns={
    'Employee ID': 'Unique Learners',
    'Learning Hrs': 'Total Learning Hours',
    'Verified Completions': 'Total Verified Completions',
    'Completion Percentage': 'Avg Completion %'
}, inplace=True)

# --- Derived KPIs ---
country_summary['Learner Engagement Index'] = (
    country_summary['Total Learning Hours'] / country_summary['Unique Learners']
).round(2)

country_summary['Learning Efficiency'] = (
    country_summary['Total Verified Completions'] / country_summary['Total Learning Hours']
).replace([float('inf'), -float('inf')], 0).fillna(0).round(2)

if 'provider_summary' in locals():
    provider_summary['Completion Efficiency'] = (
        provider_summary['Verified Completions'] / provider_summary['Learning Hrs']
    ).replace([float('inf'), -float('inf')], 0).fillna(0).round(2)


# -------------------------- STEP 4: VISUALIZATION ------------------------

# Matplotlib static bar chart
plt.figure(figsize=(12, 6))
plt.bar(country_summary['Country'], country_summary['Total Learning Hours'])
plt.title('Total Learning Hours by Country', fontsize=14, weight='bold')
plt.xlabel('Country')
plt.ylabel('Learning Hours')
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# Plotly interactive chart
fig = px.bar(
    country_summary,
    x='Country',
    y='Total Learning Hours',
    color='Avg Completion %',
    hover_data=['Unique Learners', 'Total Verified Completions'],
    title='Global Learning Hours by Country (Interactive)'
)
fig.show()

#----------------

# ==========================================================
# ADVANCED VISUALIZATIONS FOR BUSINESS INSIGHTS
# ==========================================================

# 1️⃣ Scatter Plot – Engagement vs Efficiency
fig4 = px.scatter(
    country_summary,
    x='Learner Engagement Index',
    y='Learning Efficiency',
    color='Country',
    size='Unique Learners',
    title='Engagement vs Efficiency by Country'
)
fig4.show()

# 2️⃣ Treemap – Country → SBU → BU
if 'sbu_summary' in locals():
    fig5 = px.treemap(
        sbu_summary,
        path=['Country', 'SBU LABEL', 'BU LABEL'],
        values='Learning Hrs',
        color='Completion Percentage',
        title='Learning Distribution by Country, SBU, BU'
    )
    fig5.show()

# 3️⃣ Provider Efficiency Pie
if 'provider_summary' in locals():
    top_providers_eff = provider_summary.sort_values(
        'Completion Efficiency', ascending=False).head(5)
    fig6 = px.pie(
        top_providers_eff,
        names='Provider',
        values='Completion Efficiency',
        title='Top 5 Providers by Learning Efficiency'
    )
    fig6.show()

# -------------------------- STEP 5: ADDITIONAL ANALYSIS ------------------

# Top 5 Providers by Learning Hours
top_providers = (
    df.groupby('Provider')['Learning Hrs']
    .sum()
    .sort_values(ascending=False)
    .head(5)
    .reset_index()
)

fig2 = px.pie(
    top_providers,
    names='Provider',
    values='Learning Hrs',
    title='Top 5 Learning Providers by Learning Hours'
)
fig2.show()

# Monthly trend (based on Completion Date)
if 'Completion Date' in df.columns:
    df['Month'] = pd.to_datetime(df['Completion Date'], errors='coerce').dt.to_period('M').astype(str)
    monthly_country = df.groupby(['Month','Country']).agg({
        'Learning Hrs':'sum',
        'Verified Completions':'sum'
        }).reset_index()
    fig3 = px.line(monthly_country, x='Month', y='Learning Hrs', title='Monthly Learning Hours Trend')
    fig3.show()

# Multi-country trend line
if 'monthly_country' in locals():
    fig7 = px.line(
        monthly_country,
        x='Month',
        y='Learning Hrs',
        color='Country',
        title='Monthly Learning Trend by Country'
    )
    fig7.show()

# -------------------------- STEP 6: EXPORT CLEAN DATA --------------------

# Create output folder
output_folder = "Processed_Output"
os.makedirs(output_folder, exist_ok=True)

# Save country summary for Power BI
output_path = os.path.join(output_folder, f"Country_Summary_{datetime.now().strftime('%Y_%m_%d')}.csv")
country_summary.to_csv(output_path, index=False)

# ==========================================================
# EXPORT EXTENDED SUMMARIES FOR BI DASHBOARDING
# ==========================================================
if 'sbu_summary' in locals():
    sbu_summary.to_csv(os.path.join(output_folder, 'SBU_BU_Summary.csv'), index=False)

if 'provider_summary' in locals():
    provider_summary.to_csv(os.path.join(output_folder, 'Provider_Summary.csv'), index=False)

if 'monthly_country' in locals():
    monthly_country.to_csv(os.path.join(output_folder, 'Monthly_Country_Trend.csv'), index=False)

print(f"\n📊 Processed summary exported successfully to: {output_path}")

