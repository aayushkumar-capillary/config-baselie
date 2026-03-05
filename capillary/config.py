import os


class Config:
    HOST = os.getenv("CAPILLARY_HOST", "apac2.intouch.capillarytech.com")
    ORG_ID = int(os.getenv("CAPILLARY_ORG_ID", "0")) or None
    API_USERNAME = os.getenv("CAPILLARY_USERNAME", "")
    API_PASSWORD = os.getenv("CAPILLARY_PASSWORD", "")
