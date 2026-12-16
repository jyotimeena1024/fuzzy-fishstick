"""The one declared schema for the 311 feed. A new customer feed means a new copy of this table, not new code."""

COLUMNS = {  # column -> declared type
    "unique_key": "int",
    "created_date": "timestamp",
    "closed_date": "timestamp",
    "agency": "text",
    "complaint_type": "text",
    "descriptor": "text",
    "location_type": "text",
    "incident_zip": "text",
    "incident_address": "text",
    "city": "text",
    "status": "text",
    "resolution_description": "text",
    "resolution_action_updated_date": "timestamp",
    "community_board": "text",
    "borough": "text",
    "latitude": "float",
    "longitude": "float",
    "open_data_channel_type": "text",
}
