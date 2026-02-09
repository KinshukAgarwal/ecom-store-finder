import pandas as pd

tranco_mil = "./tranco_list.csv"
majestic_mil = "./majestic_million.csv"

tm = pd.read_csv(tranco_mil)
mm = pd.read_csv(majestic_mil)

# print(tm['domain'])
# print(mm['Domain'])

combine_df = pd.concat([tm['domain'], mm['Domain']], ignore_index=True)

print(type(combine_df)) 

# combine_df.columns = ['ID', 'DOMAIN']

print("#"*20)
print(combine_df)
print("#"*20)

combine_df = combine_df.drop_duplicates()

print("#"*20)
print(combine_df)
print("#"*20)

combine_df.to_csv('combined_data')