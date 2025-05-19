"""
Client Journey Tracking Routes
This module provides routes for tracking the complete client experience
from booking to post-treatment.
"""
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from datetime import datetime, timedelta
import json

from app import app, db
from models_journey import (
    ClientJourney, JourneyTouchpoint, JourneyMilestone,
    JourneyTemplate, FollowUpTask, JourneyFeedback
)
from models import Client, Appointment, User
from utils import send_email

# Journey Management Routes
@app.route('/journeys', methods=['GET'])
@login_required
def journeys_home():
    """
    Main client journey dashboard
    """
    # Get active journeys
    active_journeys = ClientJourney.query.filter_by(status='active').all()
    
    # Get recent touchpoints
    recent_touchpoints = JourneyTouchpoint.query.order_by(
        JourneyTouchpoint.touchpoint_time.desc()
    ).limit(10).all()
    
    # Get upcoming follow-ups
    upcoming_followups = FollowUpTask.query.filter_by(
        status='pending'
    ).filter(
        FollowUpTask.scheduled_date > datetime.now()
    ).order_by(FollowUpTask.scheduled_date).limit(10).all()
    
    # Get journey templates
    templates = JourneyTemplate.query.filter_by(is_active=True).all()
    
    return render_template(
        'journeys/home.html',
        active_journeys=active_journeys,
        recent_touchpoints=recent_touchpoints,
        upcoming_followups=upcoming_followups,
        templates=templates
    )

@app.route('/journeys/templates', methods=['GET'])
@login_required
def list_journey_templates():
    """
    List all journey templates
    """
    templates = JourneyTemplate.query.all()
    return render_template('journeys/templates.html', templates=templates)

@app.route('/journeys/templates/new', methods=['GET', 'POST'])
@login_required
def create_journey_template():
    """
    Create a new journey template
    """
    if request.method == 'POST':
        try:
            # Get form data
            name = request.form.get('name')
            description = request.form.get('description')
            
            # Parse goals JSON
            goals_json = request.form.get('default_goals')
            try:
                goals = json.loads(goals_json) if goals_json else []
            except json.JSONDecodeError:
                flash('Invalid JSON format for goals', 'danger')
                return redirect(url_for('create_journey_template'))
            
            # Parse touchpoint schedule JSON
            touchpoint_json = request.form.get('touchpoint_schedule')
            try:
                touchpoints = json.loads(touchpoint_json) if touchpoint_json else []
            except json.JSONDecodeError:
                flash('Invalid JSON format for touchpoint schedule', 'danger')
                return redirect(url_for('create_journey_template'))
            
            # Parse milestone schedule JSON
            milestone_json = request.form.get('milestone_schedule')
            try:
                milestones = json.loads(milestone_json) if milestone_json else []
            except json.JSONDecodeError:
                flash('Invalid JSON format for milestone schedule', 'danger')
                return redirect(url_for('create_journey_template'))
            
            # Create template
            template = JourneyTemplate(
                name=name,
                description=description,
                created_by=current_user.id
            )
            
            # Set JSON data
            template.set_default_goals(goals)
            template.set_touchpoint_schedule(touchpoints)
            template.set_milestone_schedule(milestones)
            
            db.session.add(template)
            db.session.commit()
            
            flash(f'Journey template "{name}" created successfully', 'success')
            return redirect(url_for('list_journey_templates'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating journey template: {e}")
            flash(f'Error creating journey template: {str(e)}', 'danger')
            return redirect(url_for('create_journey_template'))
    
    # GET request - render form
    return render_template('journeys/create_template.html')

@app.route('/journeys/templates/<int:template_id>', methods=['GET'])
@login_required
def view_journey_template(template_id):
    """
    View a journey template's details
    """
    template = JourneyTemplate.query.get_or_404(template_id)
    
    # Get active journeys using this template
    journeys = ClientJourney.query.filter_by(
        template_id=template_id, 
        status='active'
    ).all()
    
    return render_template(
        'journeys/view_template.html',
        template=template,
        journeys=journeys,
        default_goals=template.get_default_goals(),
        touchpoint_schedule=template.get_touchpoint_schedule(),
        milestone_schedule=template.get_milestone_schedule()
    )

# Client Journey Routes
@app.route('/clients/<int:client_id>/journey/new', methods=['GET', 'POST'])
@login_required
def start_client_journey(client_id):
    """
    Start a new journey for a client
    """
    client = Client.query.get_or_404(client_id)
    
    if request.method == 'POST':
        try:
            # Check if there's already an active journey for this client
            existing_journey = ClientJourney.query.filter_by(
                client_id=client_id,
                status='active'
            ).first()
            
            if existing_journey:
                flash(f'Client already has an active journey. Please complete or end the current journey first.', 'warning')
                return redirect(url_for('client_profile', client_id=client_id))
            
            # Get form data
            notes = request.form.get('notes')
            template_id = request.form.get('template_id')
            goals_json = request.form.get('goals')
            initial_assessment = request.form.get('initial_assessment')
            
            # Create journey
            journey = ClientJourney(
                client_id=client_id,
                notes=notes,
                initial_assessment=initial_assessment,
                created_by=current_user.id
            )
            
            # Set goals
            if goals_json:
                try:
                    goals = json.loads(goals_json)
                    journey.set_goals(goals)
                except json.JSONDecodeError:
                    flash('Invalid JSON format for goals, using empty goals list', 'warning')
                    journey.set_goals([])
            
            db.session.add(journey)
            db.session.commit()
            
            # If a template was selected, apply it
            if template_id:
                template = JourneyTemplate.query.get(template_id)
                if template:
                    # Apply template goals if no goals were specified
                    if not goals_json:
                        journey.set_goals(template.get_default_goals())
                    
                    # Schedule touchpoints based on template
                    schedule_touchpoints_from_template(journey.id, template)
                    
                    # Schedule milestones based on template
                    schedule_milestones_from_template(journey.id, template)
                    
                    db.session.commit()
            
            flash(f'Journey started for {client.first_name} {client.last_name}', 'success')
            return redirect(url_for('view_client_journey', journey_id=journey.id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error starting client journey: {e}")
            flash(f'Error starting client journey: {str(e)}', 'danger')
            return redirect(url_for('start_client_journey', client_id=client_id))
    
    # GET request - render form
    templates = JourneyTemplate.query.filter_by(is_active=True).all()
    
    # Check if client already has an active journey
    existing_journey = ClientJourney.query.filter_by(
        client_id=client_id,
        status='active'
    ).first()
    
    if existing_journey:
        flash(f'Client already has an active journey. Please complete or end the current journey first.', 'warning')
        return redirect(url_for('client_profile', client_id=client_id))
    
    return render_template(
        'journeys/start_journey.html',
        client=client,
        templates=templates
    )

@app.route('/journeys/<int:journey_id>', methods=['GET'])
@login_required
def view_client_journey(journey_id):
    """
    View a client's journey details
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    client = journey.client
    
    # Get all touchpoints in chronological order
    touchpoints = JourneyTouchpoint.query.filter_by(
        journey_id=journey_id
    ).order_by(JourneyTouchpoint.touchpoint_time.desc()).all()
    
    # Get all milestones in chronological order
    milestones = JourneyMilestone.query.filter_by(
        journey_id=journey_id
    ).order_by(JourneyMilestone.achieved_date.desc()).all()
    
    # Get pending follow-ups
    pending_followups = FollowUpTask.query.filter_by(
        journey_id=journey_id,
        status='pending'
    ).order_by(FollowUpTask.scheduled_date).all()
    
    # Get client feedback
    feedback = JourneyFeedback.query.filter_by(
        journey_id=journey_id
    ).order_by(JourneyFeedback.submitted_date.desc()).all()
    
    return render_template(
        'journeys/view_journey.html',
        journey=journey,
        client=client,
        touchpoints=touchpoints,
        milestones=milestones,
        pending_followups=pending_followups,
        feedback=feedback,
        goals=journey.get_goals()
    )

@app.route('/journeys/<int:journey_id>/touchpoint/add', methods=['GET', 'POST'])
@login_required
def add_touchpoint(journey_id):
    """
    Add a touchpoint to a client journey
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            touchpoint_type = request.form.get('touchpoint_type')
            description = request.form.get('description')
            touchpoint_time_str = request.form.get('touchpoint_time')
            related_id = request.form.get('related_id')
            related_type = request.form.get('related_type')
            notes = request.form.get('notes')
            outcome = request.form.get('outcome')
            follow_up_needed = 'follow_up_needed' in request.form
            
            # Parse touchpoint time
            if touchpoint_time_str:
                touchpoint_time = datetime.strptime(touchpoint_time_str, '%Y-%m-%dT%H:%M')
            else:
                touchpoint_time = datetime.utcnow()
            
            # Create touchpoint
            touchpoint = JourneyTouchpoint(
                journey_id=journey_id,
                touchpoint_type=touchpoint_type,
                description=description,
                touchpoint_time=touchpoint_time,
                related_id=related_id,
                related_type=related_type,
                staff_id=current_user.id,
                notes=notes,
                outcome=outcome,
                follow_up_needed=follow_up_needed
            )
            
            # If follow-up is needed, get follow-up details
            if follow_up_needed:
                follow_up_date_str = request.form.get('follow_up_date')
                follow_up_type = request.form.get('follow_up_type')
                follow_up_notes = request.form.get('follow_up_notes')
                
                # Parse follow-up date
                if follow_up_date_str:
                    follow_up_date = datetime.strptime(follow_up_date_str, '%Y-%m-%dT%H:%M')
                    touchpoint.follow_up_date = follow_up_date
                    touchpoint.follow_up_type = follow_up_type
                    touchpoint.follow_up_notes = follow_up_notes
                    
                    # Create follow-up task
                    task = FollowUpTask(
                        client_id=journey.client_id,
                        journey_id=journey_id,
                        touchpoint_id=None,  # Will be set after touchpoint is committed
                        follow_up_type=follow_up_type,
                        subject=f"Follow-up: {description}",
                        message=follow_up_notes,
                        scheduled_date=follow_up_date,
                        created_by=current_user.id
                    )
                    
                    db.session.add(task)
            
            db.session.add(touchpoint)
            db.session.commit()
            
            # If we created a follow-up task, update its touchpoint_id
            if follow_up_needed and 'task' in locals():
                task.touchpoint_id = touchpoint.id
                db.session.commit()
            
            flash('Touchpoint added successfully', 'success')
            return redirect(url_for('view_client_journey', journey_id=journey_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error adding touchpoint: {e}")
            flash(f'Error adding touchpoint: {str(e)}', 'danger')
            return redirect(url_for('add_touchpoint', journey_id=journey_id))
    
    # GET request - render form
    # Get related items for selection
    appointments = Appointment.query.filter_by(
        client_id=journey.client_id
    ).order_by(Appointment.start_time.desc()).limit(10).all()
    
    return render_template(
        'journeys/add_touchpoint.html',
        journey=journey,
        client=journey.client,
        appointments=appointments
    )

@app.route('/journeys/<int:journey_id>/milestone/add', methods=['GET', 'POST'])
@login_required
def add_milestone(journey_id):
    """
    Add a milestone to a client journey
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            milestone_type = request.form.get('milestone_type')
            title = request.form.get('title')
            description = request.form.get('description')
            achieved_date_str = request.form.get('achieved_date')
            notes = request.form.get('notes')
            
            # Parse achieved date
            if achieved_date_str:
                achieved_date = datetime.strptime(achieved_date_str, '%Y-%m-%d')
            else:
                achieved_date = datetime.utcnow()
            
            # Create milestone
            milestone = JourneyMilestone(
                journey_id=journey_id,
                milestone_type=milestone_type,
                title=title,
                description=description,
                achieved_date=achieved_date,
                staff_id=current_user.id,
                notes=notes
            )
            
            db.session.add(milestone)
            db.session.commit()
            
            flash('Milestone added successfully', 'success')
            return redirect(url_for('view_client_journey', journey_id=journey_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error adding milestone: {e}")
            flash(f'Error adding milestone: {str(e)}', 'danger')
            return redirect(url_for('add_milestone', journey_id=journey_id))
    
    # GET request - render form
    return render_template(
        'journeys/add_milestone.html',
        journey=journey,
        client=journey.client
    )

@app.route('/journeys/<int:journey_id>/complete', methods=['POST'])
@login_required
def complete_journey(journey_id):
    """
    Mark a client journey as completed
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    
    try:
        # Update journey status
        journey.status = 'completed'
        journey.updated_at = datetime.utcnow()
        
        # Add a completion milestone
        milestone = JourneyMilestone(
            journey_id=journey_id,
            milestone_type='completion',
            title='Journey Completed',
            description='Client journey has been successfully completed',
            achieved_date=datetime.utcnow(),
            staff_id=current_user.id,
            notes=request.form.get('completion_notes')
        )
        
        db.session.add(milestone)
        db.session.commit()
        
        flash('Client journey marked as completed', 'success')
        return redirect(url_for('view_client_journey', journey_id=journey_id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error completing journey: {e}")
        flash(f'Error completing journey: {str(e)}', 'danger')
        return redirect(url_for('view_client_journey', journey_id=journey_id))

@app.route('/journeys/<int:journey_id>/followup/add', methods=['GET', 'POST'])
@login_required
def add_followup(journey_id):
    """
    Add a follow-up task to a client journey
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            follow_up_type = request.form.get('follow_up_type')
            subject = request.form.get('subject')
            message = request.form.get('message')
            scheduled_date_str = request.form.get('scheduled_date')
            
            # Parse scheduled date
            if scheduled_date_str:
                scheduled_date = datetime.strptime(scheduled_date_str, '%Y-%m-%dT%H:%M')
            else:
                scheduled_date = datetime.utcnow() + timedelta(days=7)  # Default to 1 week later
            
            # Create follow-up task
            task = FollowUpTask(
                client_id=journey.client_id,
                journey_id=journey_id,
                follow_up_type=follow_up_type,
                subject=subject,
                message=message,
                scheduled_date=scheduled_date,
                created_by=current_user.id
            )
            
            db.session.add(task)
            db.session.commit()
            
            flash('Follow-up task scheduled successfully', 'success')
            return redirect(url_for('view_client_journey', journey_id=journey_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error scheduling follow-up: {e}")
            flash(f'Error scheduling follow-up: {str(e)}', 'danger')
            return redirect(url_for('add_followup', journey_id=journey_id))
    
    # GET request - render form
    return render_template(
        'journeys/add_followup.html',
        journey=journey,
        client=journey.client
    )

@app.route('/followups/<int:followup_id>/send', methods=['POST'])
@login_required
def send_followup(followup_id):
    """
    Send a follow-up task now
    """
    followup = FollowUpTask.query.get_or_404(followup_id)
    
    try:
        if followup.follow_up_type == 'email':
            # Send email follow-up
            client = Client.query.get(followup.client_id)
            
            if not client.email:
                flash('Client does not have an email address', 'warning')
                return redirect(url_for('view_client_journey', journey_id=followup.journey_id))
            
            # Send email
            success = send_email(
                client.email,
                followup.subject,
                text_content=followup.message
            )
            
            if success:
                followup.status = 'sent'
                followup.sent_date = datetime.utcnow()
                db.session.commit()
                
                flash('Follow-up email sent successfully', 'success')
            else:
                followup.status = 'failed'
                followup.error_message = 'Failed to send email'
                db.session.commit()
                
                flash('Failed to send follow-up email', 'danger')
        else:
            # Mark other follow-up types as sent
            followup.status = 'sent'
            followup.sent_date = datetime.utcnow()
            db.session.commit()
            
            flash(f'Follow-up marked as sent. Please manually {followup.follow_up_type} the client.', 'success')
        
        return redirect(url_for('view_client_journey', journey_id=followup.journey_id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error sending follow-up: {e}")
        flash(f'Error sending follow-up: {str(e)}', 'danger')
        return redirect(url_for('view_client_journey', journey_id=followup.journey_id))

@app.route('/journeys/<int:journey_id>/feedback/add', methods=['GET', 'POST'])
@login_required
def add_feedback(journey_id):
    """
    Add client feedback to a journey
    """
    journey = ClientJourney.query.get_or_404(journey_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            feedback_type = request.form.get('feedback_type')
            rating = request.form.get('rating')
            comments = request.form.get('comments')
            appointment_id = request.form.get('appointment_id')
            
            # Create feedback entry
            feedback = JourneyFeedback(
                journey_id=journey_id,
                appointment_id=appointment_id,
                client_id=journey.client_id,
                feedback_type=feedback_type,
                rating=rating,
                comments=comments,
                staff_reviewed=True,  # Since staff is adding it
                reviewed_by=current_user.id,
                reviewed_date=datetime.utcnow()
            )
            
            db.session.add(feedback)
            db.session.commit()
            
            flash('Feedback added successfully', 'success')
            return redirect(url_for('view_client_journey', journey_id=journey_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error adding feedback: {e}")
            flash(f'Error adding feedback: {str(e)}', 'danger')
            return redirect(url_for('add_feedback', journey_id=journey_id))
    
    # GET request - render form
    # Get recent appointments for selection
    appointments = Appointment.query.filter_by(
        client_id=journey.client_id
    ).order_by(Appointment.start_time.desc()).limit(10).all()
    
    return render_template(
        'journeys/add_feedback.html',
        journey=journey,
        client=journey.client,
        appointments=appointments
    )

# Helper functions
def schedule_touchpoints_from_template(journey_id, template):
    """
    Schedule touchpoints based on a journey template
    
    Args:
        journey_id (int): ID of the client journey
        template (JourneyTemplate): The template to apply
    """
    touchpoints = template.get_touchpoint_schedule()
    
    for tp in touchpoints:
        # Calculate the scheduled date based on days_from_start
        days_from_start = tp.get('days_from_start', 0)
        scheduled_date = datetime.utcnow() + timedelta(days=days_from_start)
        
        # Create follow-up task
        task = FollowUpTask(
            client_id=ClientJourney.query.get(journey_id).client_id,
            journey_id=journey_id,
            follow_up_type=tp.get('type', 'email'),
            subject=tp.get('subject', 'Follow-up'),
            message=tp.get('message', ''),
            scheduled_date=scheduled_date,
            created_by=current_user.id
        )
        
        db.session.add(task)

def schedule_milestones_from_template(journey_id, template):
    """
    Schedule milestones based on a journey template
    
    Args:
        journey_id (int): ID of the client journey
        template (JourneyTemplate): The template to apply
    """
    milestones = template.get_milestone_schedule()
    
    for ms in milestones:
        # Calculate the expected date based on days_from_start
        days_from_start = ms.get('days_from_start', 0)
        expected_date = datetime.utcnow() + timedelta(days=days_from_start)
        
        # Create milestone (in pending status)
        milestone = JourneyMilestone(
            journey_id=journey_id,
            milestone_type=ms.get('type', 'goal'),
            title=ms.get('title', 'Expected Milestone'),
            description=ms.get('description', ''),
            achieved_date=None,  # Will be set when achieved
            staff_id=current_user.id,
            notes=f"Expected achievement date: {expected_date.strftime('%Y-%m-%d')}"
        )
        
        db.session.add(milestone)