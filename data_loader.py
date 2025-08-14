import os

DATA_DIR = os.path.join(os.path.dirname(__file__), 'cleaned_data_v4')

def load_studies_data():
    """Load and filter studies data from JSON file"""
    studies_path = os.path.join(DATA_DIR, 'studies_canonicalized.json')
    with open(studies_path, 'r') as f:
        studies_data = json.load(f)
    studies_data = [record for record in studies_data if record and 'nctId' in record]
    df = pd.DataFrame(studies_data)
    return df

def load_conditions_data():
    """Load conditions data and create mapping dictionary"""
    conditions_path = os.path.join(DATA_DIR, 'conditions.json')
    with open(conditions_path, 'r') as f:
        conditions_data = json.load(f)
    conditions_dict = {}
    for record in conditions_data:
        if record and 'nctId' in record and 'condition' in record:
            nct_id = record['nctId']
            if nct_id not in conditions_dict:
                conditions_dict[nct_id] = record['condition']
    return conditions_dict
