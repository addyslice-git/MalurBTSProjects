# python -m streamlit run c:/Users/aman.sharma7/AutomationProjectsBTS/dashboard.py
import streamlit as st
import pandas as pd
import plotly.express as px

from functions import PackingDataPath, PicklistDataPath
# Set a title for the dashboard
st.title('Simple Interactive Dashboard')
packing_df = pd.read_csv(PackingDataPath)
picking_df= pd.read_csv(PicklistDataPath)

# --- Data Processing Logic ---
def process_data(packing_df, picking_df):
    # Process packing data: count unique Shipment IDs per time bucket
    picking_summary = picking_df.groupby('time_bucket')['Qty Picked'].sum().reset_index()
 
    shipment_summary = packing_df.groupby('time_bucket')['Shipment ID'].count().reset_index()


    # Process picking data: sum the Qty Picked per time bucket
    picking_summary = picking_df.groupby('time_bucket')['Qty Picked'].sum().reset_index()

    # Combine the two summaries into a single DataFrame
    combined_df = pd.merge(shipment_summary, picking_summary, on='time_bucket', how='outer').fillna(0)
    return combined_df.rename(columns={'Shipment ID': 'Qty Packed', 'Qty Picked': 'Qty Picked'})

    return combined_df
# st.set_page_config(
#         page_title="Picking & Packing Dashboard",
#         layout="wide"
#     )
# st.title("📦 Picking and Packing Dashboard")

# st.markdown("""
#         This dashboard visualizes the quantities of items picked and packed over time buckets.
# #     """)
# # # Process and combine the data
# if not packing_df.empty and not picking_df.empty:
#     combined_data = process_data(packing_df, picking_df)
    
#     st.subheader("Data Summary by Time Bucket")
#     st.dataframe(combined_data)

#     # Create the interactive chart using Plotly
#     fig = px.line(
#         combined_data,
#         x='time_bucket',
#         y=['Qty Packed', 'Qty Picked'],
#         title='Picking and Packing Quantities Over Time',
#         labels={'time_bucket': 'Time Bucket', 'value': 'Quantity'},
#         color_discrete_map={
#             'Qty Packed': 'rgb(255, 127, 80)', # Coral color for packed
#             'Qty Picked': 'rgb(31, 119, 180)' # Blue color for picked
#         }
#     )
    

#     fig.update_layout(xaxis_title="Time Bucket", yaxis_title="Quantity")
#     fig.update_traces(mode='lines+markers', marker={'size': 8})
    
#     st.subheader("Time Series")
#     st.plotly_chart(fig, use_container_width=True)

# else:
#     st.warning("No data available to display. Please check the data source.")





# Process and combine the data
if not packing_df.empty and not picking_df.empty:
    combined_data = process_data(packing_df, picking_df)
    
    st.subheader("Data Summary by Time Bucket")
    st.dataframe(combined_data)

    # Create the interactive bar chart using Plotly Express
    fig = px.bar(
        combined_data,
        x='time_bucket',
        y=[ 'Qty Picked','Qty Packed'],
        title='Picking and Packing Quantities Over Time',
        labels={'time_bucket': 'Time Bucket', 'value': 'Quantity'},
        color_discrete_map={
            'Qty Packed': 'rgb(255, 127, 80)', # Coral color for packed
            'Qty Picked': 'rgb(31, 119, 180)' # Blue color for picked
        },
        barmode='group',
        text_auto=True # Automatically adds text labels to the bars
    )

    fig.update_layout(xaxis_title="Time Bucket", yaxis_title="Quantity")
    
    st.subheader("Time-Series Chart")
    st.plotly_chart(fig, use_container_width=True)

else:
    st.warning("No data available to display. Please check the data source.")



