"""
Script to add some test fundraising campaigns and donations
"""

from datetime import datetime, timedelta
from app import app, db
from models import FundraisingCampaign, FundraisingDonation

def create_test_fundraising_data():
    """Create test fundraising campaigns and donations"""
    
    # Create campaigns
    campaigns = [
        {
            'name': 'Harmony Within Expansion',
            'description': 'Help us expand our Harmony Within program to serve more people in need. This program provides healing services to underserved communities.',
            'target_amount': 15000.00,
            'current_amount': 9750.00,
            'start_date': datetime.now() - timedelta(days=20),
            'end_date': datetime.now() + timedelta(days=10),
            'is_active': True,
            'is_featured': True,
            'category': 'Community',
            'image_url': '/static/img/harmony_program.jpg'
        },
        {
            'name': 'Healing Hands Scholarship',
            'description': 'Fund scholarships for practitioner training in traditional Hawaiian healing practices to preserve cultural knowledge.',
            'target_amount': 8000.00,
            'current_amount': 2450.00,
            'start_date': datetime.now() - timedelta(days=5),
            'end_date': datetime.now() + timedelta(days=25),
            'is_active': True,
            'is_featured': False,
            'category': 'Education',
            'image_url': '/static/img/scholarship.jpg'
        },
        {
            'name': 'New Treatment Room Equipment',
            'description': 'Help us purchase new specialized equipment for our treatment rooms to enhance healing services.',
            'target_amount': 5000.00,
            'current_amount': 4200.00,
            'start_date': datetime.now() - timedelta(days=15),
            'end_date': datetime.now() + timedelta(days=15),
            'is_active': True,
            'is_featured': True,
            'category': 'Equipment',
            'image_url': '/static/img/treatment_room.jpg'
        },
        {
            'name': 'Community Wellness Day',
            'description': 'Annual free wellness day offering services to community members who cannot afford care.',
            'target_amount': 3500.00,
            'current_amount': 1200.00,
            'start_date': datetime.now() - timedelta(days=2),
            'end_date': datetime.now() + timedelta(days=28),
            'is_active': True,
            'is_featured': False,
            'category': 'Event',
            'image_url': '/static/img/community_day.jpg'
        }
    ]
    
    # Add campaigns to database
    created_campaigns = []
    for campaign_data in campaigns:
        # Check if campaign already exists
        existing = FundraisingCampaign.query.filter_by(name=campaign_data['name']).first()
        if existing:
            print(f"Campaign '{campaign_data['name']}' already exists, skipping")
            created_campaigns.append(existing)
            continue
            
        campaign = FundraisingCampaign(**campaign_data)
        db.session.add(campaign)
        created_campaigns.append(campaign)
        print(f"Created campaign: {campaign.name}")
    
    # Commit to get campaign IDs
    db.session.commit()
    
    # Create sample donations for each campaign
    donations = [
        # For Harmony Within Expansion
        {
            'campaign_id': created_campaigns[0].id,
            'donor_name': 'Maria Sanchez',
            'donor_email': 'maria@example.com',
            'amount': 2500.00,
            'is_anonymous': False,
            'message': 'The Harmony Within program changed my life. Happy to support its expansion!'
        },
        {
            'campaign_id': created_campaigns[0].id,
            'donor_name': 'Anonymous Donor',
            'donor_email': 'anon123@example.com',
            'amount': 5000.00,
            'is_anonymous': True,
            'message': 'Keep up the great work!'
        },
        {
            'campaign_id': created_campaigns[0].id,
            'donor_name': 'Robert Johnson',
            'donor_email': 'robert@example.com',
            'amount': 1200.00,
            'is_anonymous': False,
            'message': 'Honored to support this important community resource.'
        },
        {
            'campaign_id': created_campaigns[0].id,
            'donor_name': 'Sarah Miller',
            'donor_email': 'sarah@example.com',
            'amount': 1050.00,
            'is_anonymous': False,
            'message': 'This program deserves all the support it can get!'
        },
        
        # For Healing Hands Scholarship
        {
            'campaign_id': created_campaigns[1].id,
            'donor_name': 'David Lee',
            'donor_email': 'david@example.com',
            'amount': 1000.00,
            'is_anonymous': False,
            'message': 'Education is the key to preserving these traditions.'
        },
        {
            'campaign_id': created_campaigns[1].id,
            'donor_name': 'Jennifer Wong',
            'donor_email': 'jennifer@example.com',
            'amount': 750.00,
            'is_anonymous': False,
            'message': 'Happy to support the future generation of healers!'
        },
        {
            'campaign_id': created_campaigns[1].id,
            'donor_name': 'Anonymous',
            'donor_email': 'anon456@example.com',
            'amount': 700.00,
            'is_anonymous': True,
            'message': None
        },
        
        # For New Treatment Room Equipment
        {
            'campaign_id': created_campaigns[2].id,
            'donor_name': 'Michael Chang',
            'donor_email': 'michael@example.com',
            'amount': 2000.00,
            'is_anonymous': False,
            'message': 'Excited to see the new equipment in action!'
        },
        {
            'campaign_id': created_campaigns[2].id,
            'donor_name': 'Lisa Johnson',
            'donor_email': 'lisa@example.com',
            'amount': 1500.00,
            'is_anonymous': False,
            'message': 'This will make a huge difference for patients.'
        },
        {
            'campaign_id': created_campaigns[2].id,
            'donor_name': 'Anonymous Supporter',
            'donor_email': 'anon789@example.com',
            'amount': 700.00,
            'is_anonymous': True,
            'message': 'Keep healing!'
        },
        
        # For Community Wellness Day
        {
            'campaign_id': created_campaigns[3].id,
            'donor_name': 'Emma Rodriguez',
            'donor_email': 'emma@example.com',
            'amount': 500.00,
            'is_anonymous': False,
            'message': 'Community wellness day is my favorite event of the year!'
        },
        {
            'campaign_id': created_campaigns[3].id,
            'donor_name': 'James Wilson',
            'donor_email': 'james@example.com',
            'amount': 700.00,
            'is_anonymous': False,
            'message': 'Looking forward to this year\'s event!'
        }
    ]
    
    # Add donations to database
    for donation_data in donations:
        # Check if similar donation already exists to avoid duplicates
        existing = FundraisingDonation.query.filter_by(
            campaign_id=donation_data['campaign_id'],
            donor_email=donation_data['donor_email'],
            amount=donation_data['amount']
        ).first()
        
        if existing:
            print(f"Similar donation from {donation_data['donor_name']} already exists, skipping")
            continue
            
        donation = FundraisingDonation(**donation_data)
        db.session.add(donation)
        print(f"Created donation from: {donation.donor_name}")
    
    db.session.commit()
    print("Test fundraising data created successfully")

if __name__ == "__main__":
    with app.app_context():
        create_test_fundraising_data()