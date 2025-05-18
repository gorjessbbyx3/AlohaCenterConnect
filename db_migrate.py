"""
Database migration script to update the schema with our new columns.
This script adds new columns to existing tables without losing data.
"""
import logging
from app import app, db
from sqlalchemy import text
from models import Appointment, Pet, Business, Donor, Donation, Event, EventRegistration, PetVaccination

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_columns():
    """Add new columns to existing tables safely using ALTER TABLE statements"""
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        
        try:
            # Check and add columns to Appointment
            appointment_columns = [
                ("business_id", "INTEGER"),
                ("pet_id", "INTEGER"),
                ("event_id", "INTEGER"),
                ("appointment_type", "VARCHAR(30) DEFAULT 'standard'")
            ]
            
            # Check which columns exist already in Appointment
            result = connection.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'appointment'"
            ))
            existing_cols = [row[0] for row in result]
            
            # Add missing columns
            for col_name, col_type in appointment_columns:
                if col_name.lower() not in existing_cols:
                    logger.info(f"Adding column {col_name} to appointment table")
                    alter_sql = text(f"ALTER TABLE appointment ADD COLUMN {col_name} {col_type}")
                    connection.execute(alter_sql)
            
            # Verify if foreign key constraints already exist
            check_fk_sql = text(
                """SELECT constraint_name FROM information_schema.table_constraints 
                   WHERE table_name = 'appointment' AND constraint_type = 'FOREIGN KEY'"""
            )
            existing_constraints = [row[0] for row in connection.execute(check_fk_sql)]
            
            # Add foreign key constraints if they don't exist
            if 'fk_appointment_business' not in existing_constraints:
                try:
                    connection.execute(text(
                        """ALTER TABLE appointment 
                           ADD CONSTRAINT fk_appointment_business 
                           FOREIGN KEY (business_id) REFERENCES business (id)"""
                    ))
                    logger.info("Added foreign key constraint for business_id")
                except Exception as e:
                    logger.warning(f"Could not add business foreign key: {e}")
            
            if 'fk_appointment_pet' not in existing_constraints:
                try:
                    connection.execute(text(
                        """ALTER TABLE appointment 
                           ADD CONSTRAINT fk_appointment_pet 
                           FOREIGN KEY (pet_id) REFERENCES pet (id)"""
                    ))
                    logger.info("Added foreign key constraint for pet_id")
                except Exception as e:
                    logger.warning(f"Could not add pet foreign key: {e}")
            
            if 'fk_appointment_event' not in existing_constraints:
                try:
                    connection.execute(text(
                        """ALTER TABLE appointment 
                           ADD CONSTRAINT fk_appointment_event 
                           FOREIGN KEY (event_id) REFERENCES event (id)"""
                    ))
                    logger.info("Added foreign key constraint for event_id")
                except Exception as e:
                    logger.warning(f"Could not add event foreign key: {e}")
            
            # Make client_id nullable (since we now have business_id as an alternative)
            try:
                connection.execute(text("ALTER TABLE appointment ALTER COLUMN client_id DROP NOT NULL"))
                logger.info("Made client_id nullable in appointment table")
            except Exception as e:
                logger.warning(f"Could not make appointment.client_id nullable: {e}")
            
            # Modify Pet table to make client_id nullable (since we now have business_id)
            try:
                connection.execute(text("ALTER TABLE pet ALTER COLUMN client_id DROP NOT NULL"))
                logger.info("Made client_id nullable in pet table")
            except Exception as e:
                logger.warning(f"Could not make pet.client_id nullable: {e}")

            transaction.commit()
            logger.info("Database migration completed successfully")
            return True
            
        except Exception as e:
            transaction.rollback()
            logger.error(f"Error during migration: {e}")
            return False
        finally:
            connection.close()

if __name__ == "__main__":
    result = add_columns()
    print("Migration successful!" if result else "Migration failed!")