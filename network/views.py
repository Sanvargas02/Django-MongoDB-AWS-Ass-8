from django.shortcuts import render, redirect
from .forms import DHCPRequestForm
from . import utils
from pymongo import MongoClient
import os

# MongoDB connection - set via environment variable for security
MONGO_HOST = os.environ.get('MONGO_HOST', '127.0.0.1')
MONGO_PORT = int(os.environ.get('MONGO_PORT', '27017'))

client = MongoClient(MONGO_HOST, MONGO_PORT)
db = client['assignment8_db']
leases_col = db['leases']

# in-memory lease dict for quick allocation, initialized from DB
def load_leases_from_db():
    leases = {}
    for doc in leases_col.find({}, {"mac_address":1,"assigned_ip":1}):
        leases[doc['mac_address'].lower()] = doc['assigned_ip']
    return leases

LEASES_CACHE = load_leases_from_db()

DEFAULT_LEASE_TIME = 3600  # seconds

def index(request):
    if request.method == 'POST':
        form = DHCPRequestForm(request.POST)
        if form.is_valid():
            mac = form.cleaned_data['mac_address'].strip().lower()
            dhcp_v = form.cleaned_data['dhcp_version']
            # validate MAC
            if not utils.is_valid_mac(mac):
                form.add_error('mac_address', 'Invalid MAC format. Use 6 octets like 00:1A:2B:3C:4D:5E')
                return render(request, 'network/index.html', {'form': form})
            # compute assignment
            if dhcp_v == 'DHCPv6':
                assigned_ip = utils.eui64_from_mac(mac)
            else:
                assigned_ip = utils.allocate_ipv4(mac, LEASES_CACHE)
            # bitwise checks
            sum_even = utils.mac_sum_even(mac)
            lease_record = {
                "mac_address": mac,
                "dhcp_version": dhcp_v,
                "assigned_ip": assigned_ip,
                "lease_time": f"{DEFAULT_LEASE_TIME} seconds",
                "timestamp": utils.now_iso(),
                "mac_sum_even": sum_even
            }
            # upsert into Mongo (so same MAC updates lease)
            leases_col.update_one({"mac_address": mac}, {"$set": lease_record}, upsert=True)
            # update cache
            LEASES_CACHE[mac] = assigned_ip
            return render(request, 'network/result.html', {'lease': lease_record})
    else:
        form = DHCPRequestForm()
    return render(request, 'network/index.html', {'form': form})

def view_leases(request):
    docs = list(leases_col.find().sort('timestamp', -1))
    return render(request, 'network/leases.html', {'leases': docs})

