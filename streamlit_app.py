
import streamlit as st
from snowflake.snowpark.functions import col
from cryptography.hazmat.primitives import serialization
import pandas as pd

# ----------------------------------------
# Snowflake Key-Pair Authentication
# ----------------------------------------

auth = st.secrets["snowflake_auth"]

private_key_pem = (
    auth.get("private_key") or
    auth.get("private_key_pem")
)

private_key_passphrase = (
    auth.get("private_key_passphrase") or
    auth.get("private_key_password")
)

if not private_key_pem or not private_key_passphrase:
    st.error("Missing Snowflake private key or passphrase in Secrets")
    st.stop()

# Decrypt PEM private key in memory
private_key = serialization.load_pem_private_key(
    private_key_pem.strip().encode("utf-8"),
    password=private_key_passphrase.encode("utf-8")
)

# Convert to DER format
private_key_der = private_key.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)

# Connect to Snowflake
cnx = st.connection(
    "snowflake",
    authenticator="SNOWFLAKE_JWT",
    private_key=private_key_der
)

session = cnx.session()

# ----------------------------------------
# Smoothie App
# ----------------------------------------

st.title(":cup_with_straw: Customize Your Smoothie! :cup_with_straw:")

st.write("Choose the fruits you want in your custom Smoothie!")

name_on_order = st.text_input("Name on Smoothie:")

st.write(
    "The name on your Smoothie will be:",
    name_on_order
)

# Get fruit options from Snowflake
my_dataframe = (
    session.table("SMOOTHIES.PUBLIC.FRUIT_OPTIONS")
    .select(col("FRUIT_NAME"), col("SEARCH_ON"))
)

# Convert Snowpark DataFrame to Pandas
pd_df = my_dataframe.to_pandas()

# Get fruit names for Multiselect
fruit_options = pd_df["FRUIT_NAME"].tolist()

ingredients_list = st.multiselect(
    "Choose up to 5 ingredients:",
    fruit_options,
    max_selections=5
)

# ----------------------------------------
# Submit Order
# ----------------------------------------

if ingredients_list:
    ingredients_string = " ".join(ingredients_list)

    time_to_insert = st.button("Submit Order")

    if time_to_insert:
        if not name_on_order.strip():
            st.warning("Please enter a name on your Smoothie.")
        else:
            session.sql(
                """
                INSERT INTO SMOOTHIES.PUBLIC.ORDERS
                    (INGREDIENTS, NAME_ON_ORDER)
                VALUES (?, ?)
                """,
                params=[
                    ingredients_string,
                    name_on_order.strip()
                ]
            ).collect()

            st.success(
                "Your Smoothie is ordered!",
                icon="✅"
            )
