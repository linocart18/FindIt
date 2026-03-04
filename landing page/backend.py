from flask import Flask, request, render_template, redirect, url_for, jsonify, make_response, session
from flask_socketio import SocketIO, emit
import mysql.connector
import os
from datetime import datetime
import uuid

# -----------------------------
# DATABASE CLASS
# -----------------------------
class Database:
    def __init__(self, host, user, password, database, port=3306):
        self.__conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port,
            autocommit=True
        )
        self.__cursor = self.__conn.cursor(dictionary=True)
        print("✅ MySQL connected")

    def execute(self, query, values=None):
        self.__cursor.execute(query, values or ())

    def fetchall(self):
        return self.__cursor.fetchall()

    def fetchone(self):
        return self.__cursor.fetchone()

    def get_cursor(self):
        return self.__cursor

    def get_connection(self):
        return self.__conn


# -----------------------------
# ENTITY BASE CLASS (Inheritance & Polymorphism)
# -----------------------------
class Entity:
    def __init__(self, db, table_name):
        self._db = db
        self._table_name = table_name
        self._id = None

    def save(self):
        """Polymorphic method to be overridden by subclasses"""
        raise NotImplementedError("Subclasses must implement save()")

    def update(self):
        """Polymorphic method to be overridden by subclasses"""
        raise NotImplementedError("Subclasses must implement update()")

    def delete(self):
        if self._id:
            self._db.execute(f"DELETE FROM {self._table_name} WHERE {self._table_name[:-1]}_id=%s", (self._id,))

    @classmethod
    def find_by_id(cls, db, entity_id):
        """Polymorphic class method"""
        db.execute(f"SELECT * FROM {cls._table_name} WHERE {cls._table_name[:-1]}_id=%s", (entity_id,))
        data = db.fetchone()
        if data:
            return cls.from_dict(db, data)
        return None

    @classmethod
    def find_all(cls, db, order_by="date_reported DESC"):
        """Polymorphic class method"""
        db.execute(f"SELECT * FROM {cls._table_name} ORDER BY {order_by}")
        return [cls.from_dict(db, row) for row in db.fetchall()]

    @classmethod
    def from_dict(cls, db, data):
        """Polymorphic factory method"""
        raise NotImplementedError("Subclasses must implement from_dict()")


# -----------------------------
# ITEM CLASS (Inheritance from Entity)
# -----------------------------
class Item(Entity):
    _table_name = "items"

    def __init__(self, db, name="", category="", status="Lost", date_reported=None, description="", reported_by="Anonymous", reporter_type="Other", photo_path=None, location="", organization="", organization_email="", organization_office_address="", officer_name=""):
        super().__init__(db, self._table_name)
        self.__name = name
        self.__category = category
        self.__status = status
        self.__date_reported = date_reported or datetime.now().strftime('%Y-%m-%d')
        self.__description = description
        self.__reported_by = reported_by
        self.__reporter_type = reporter_type
        self.__photo_path = photo_path
        self.__location = location
        self.__organization = organization
        self.__organization_email = organization_email
        self.__organization_office_address = organization_office_address
        self.__officer_name = officer_name

    # Encapsulation: Properties for private attributes
    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        self.__name = value

    @property
    def category(self):
        return self.__category

    @category.setter
    def category(self, value):
        self.__category = value

    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, value):
        if value.lower() in ['lost', 'found']:
            self.__status = value.capitalize()
        else:
            raise ValueError(f"Invalid status: {value}")

    @property
    def date_reported(self):
        return self.__date_reported

    @property
    def description(self):
        return self.__description

    @description.setter
    def description(self, value):
        self.__description = value

    @property
    def reported_by(self):
        return self.__reported_by

    @property
    def reporter_type(self):
        return self.__reporter_type

    @reporter_type.setter
    def reporter_type(self, value):
        if value in ['Student', 'Teacher', 'Other']:
            self.__reporter_type = value
        else:
            raise ValueError(f"Invalid reporter_type: {value}")

    @property
    def photo_path(self):
        return self.__photo_path

    @photo_path.setter
    def photo_path(self, value):
        self.__photo_path = value

    @property
    def location(self):
        return self.__location

    @location.setter
    def location(self, value):
        self.__location = value

    @property
    def organization(self):
        return self.__organization

    @property
    def organization_email(self):
        return self.__organization_email

    @property
    def organization_office_address(self):
        return self.__organization_office_address

    @property
    def officer_name(self):
        return self.__officer_name

    @officer_name.setter
    def officer_name(self, value):
        self.__officer_name = value

    def save(self):
        """Polymorphic save method"""
        self._db.execute("""
            INSERT INTO items
            (name, category, status, date_reported, description, reported_by, reporter_type, photo_path, location, organization, organization_email, organization_office_address, officer_name)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            self.__name, self.__category, self.__status, self.__date_reported, self.__description,
            self.__reported_by, self.__reporter_type, self.__photo_path, self.__location, self.__organization,
            self.__organization_email, self.__organization_office_address, self.__officer_name
        ))
        self._id = self._db.get_cursor().lastrowid
        return self._id

    def update(self):
        """Polymorphic update method"""
        if not self._id:
            raise ValueError("Cannot update item without ID")
        self._db.execute("""
            UPDATE items
            SET name=%s, category=%s, status=%s, description=%s, date_reported=%s, reported_by=%s, reporter_type=%s, photo_path=%s, location=%s, officer_name=%s, organization=%s, organization_email=%s, organization_office_address=%s
            WHERE item_id=%s
        """, (
            self.__name, self.__category, self.__status, self.__description, self.__date_reported,
            self.__reported_by, self.__reporter_type, self.__photo_path, self.__location, self.__officer_name, self.__organization, self.__organization_email,
            self.__organization_office_address, self._id
        ))

    @classmethod
    def from_dict(cls, db, data):
        """Polymorphic factory method"""
        item = cls(db)
        item._id = data['item_id']
        item.__name = data['name']
        item.__category = data['category']
        item.__status = data['status']
        item.__date_reported = data['date_reported']
        item.__description = data['description']
        item.__reported_by = data['reported_by']
        item.__reporter_type = data.get('reporter_type', 'Other')
        item.__photo_path = data['photo_path']
        item.__location = data['location']
        item.__organization = data['organization']
        item.__organization_email = data['organization_email']
        item.__organization_office_address = data['organization_office_address']
        item.__officer_name = data.get('officer_name', '')
        return item

    def to_dict(self):
        """Convert to dictionary for templates"""
        return {
            'item_id': self._id,
            'name': self.__name,
            'category': self.__category,
            'status': self.__status,
            'date_reported': self.__date_reported,
            'description': self.__description,
            'reported_by': self.__reported_by,
            'reporter_type': self.__reporter_type,
            'photo_path': self.__photo_path,
            'location': self.__location,
            'organization': self.__organization,
            'organization_email': self.__organization_email,
            'organization_office_address': self.__organization_office_address,
            'officer_name': self.__officer_name
        }


# -----------------------------
# CLAIM CLASS (Inheritance from Entity)
# -----------------------------
class Claim(Entity):
    _table_name = "claims"

    def __init__(self, db, item_id=None, item_name="", category="", description="", reported_by="", date_reported=None, officer_name="", notes="", claimant_name="", student_id="", status="Pending", claim_completed=None):
        super().__init__(db, self._table_name)
        self.__item_id = item_id
        self.__item_name = item_name
        self.__category = category
        self.__description = description
        self.__reported_by = reported_by
        self.__date_reported = date_reported or datetime.now()
        self.__officer_name = officer_name
        self.__notes = notes
        self.__claimant_name = claimant_name
        self.__student_id = student_id
        self.__status = status
        self.__claim_completed = claim_completed

    # Encapsulation: Properties
    @property
    def item_id(self):
        return self.__item_id

    @property
    def item_name(self):
        return self.__item_name

    @property
    def category(self):
        return self.__category

    @property
    def description(self):
        return self.__description

    @property
    def reported_by(self):
        return self.__reported_by

    @property
    def date_reported(self):
        return self.__date_reported

    @property
    def officer_name(self):
        return self.__officer_name

    @officer_name.setter
    def officer_name(self, value):
        self.__officer_name = value

    @property
    def notes(self):
        return self.__notes

    @notes.setter
    def notes(self, value):
        self.__notes = value

    @property
    def claimant_name(self):
        return self.__claimant_name

    @claimant_name.setter
    def claimant_name(self, value):
        self.__claimant_name = value

    @property
    def student_id(self):
        return self.__student_id

    @student_id.setter
    def student_id(self, value):
        self.__student_id = value

    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, value):
        if value.lower() in ['pending', 'claimed']:
            self.__status = value.capitalize()
        else:
            raise ValueError(f"Invalid status: {value}")

    @property
    def claim_completed(self):
        return self.__claim_completed

    def save(self):
        """Polymorphic save method"""
        self._db.execute("""
            INSERT INTO claims
            (item_id, item_name, category, description, reported_by, date_reported,
             officer_name, notes, claimant_name, student_id, status, claim_completed)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            self.__item_id, self.__item_name, self.__category, self.__description,
            self.__reported_by, self.__date_reported, self.__officer_name, self.__notes,
            self.__claimant_name, self.__student_id, self.__status, self.__claim_completed
        ))
        self._id = self._db.get_cursor().lastrowid
        return self._id

    def update(self):
        """Polymorphic update method"""
        if not self._id:
            raise ValueError("Cannot update claim without ID")
        self._db.execute("""
            UPDATE claims
            SET claimant_name=%s, student_id=%s, officer_name=%s, notes=%s, status=%s
            WHERE claim_id=%s
        """, (
            self.__claimant_name, self.__student_id, self.__officer_name,
            self.__notes, self.__status, self._id
        ))

    def approve(self):
        """Specific method for claims"""
        self.__status = "Claimed"
        self.__claim_completed = datetime.now()
        self.update()

    @classmethod
    def from_dict(cls, db, data):
        """Polymorphic factory method"""
        claim = cls(db)
        claim._id = data['claim_id']
        claim.__item_id = data['item_id']
        claim.__item_name = data['item_name']
        claim.__category = data['category']
        claim.__description = data['description']
        claim.__reported_by = data['reported_by']
        claim.__date_reported = data['date_reported']
        claim.__officer_name = data['officer_name']
        claim.__notes = data['notes']
        claim.__claimant_name = data['claimant_name']
        claim.__student_id = data['student_id']
        claim.__status = data['status']
        claim.__claim_completed = data['claim_completed']
        return claim

    def to_dict(self):
        """Convert to dictionary for templates"""
        return {
            'claim_id': self._id,
            'item_id': self.__item_id,
            'item_name': self.__item_name,
            'category': self.__category,
            'description': self.__description,
            'reported_by': self.__reported_by,
            'date_reported': self.__date_reported,
            'officer_name': self.__officer_name,
            'notes': self.__notes,
            'claimant_name': self.__claimant_name,
            'student_id': self.__student_id,
            'status': self.__status,
            'claim_completed': self.__claim_completed
        }


# -----------------------------
# MAIN APP
# -----------------------------
class LostAndFoundApp:
    def __init__(self):
        self.app = Flask(__name__, static_folder='static', template_folder='templates')
        self.app.config['SECRET_KEY'] = 'your-secret-key-here'  # Change this to a secure key
        self.app.config['UPLOAD_FOLDER'] = os.path.join(self.app.static_folder, 'uploads')
        os.makedirs(self.app.config['UPLOAD_FOLDER'], exist_ok=True)

        # Prevent caching of admin pages to block back navigation
        @self.app.after_request
        def prevent_admin_cache(response):
            admin_paths = ['/dashboard', '/claim', '/report', '/claim-management', '/item-management',
                          '/claim/', '/item/', '/update-', '/delete-', '/approve-', '/add-claim']
            if any(request.path.startswith(path) for path in admin_paths) and 'logged_in' in session:
                response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
            return response

        self.db = Database(
            host="localhost",
            user="lf_user",
            password="strongpassword",
            database="lost_and_found_db",
            port=3306
        )

        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')

        self.register_routes()
        self.register_socket_events()

    # -----------------------------
    # ROUTES
    # -----------------------------
    def register_routes(self):
        app = self.app

        # LANDING PAGE
        @app.route('/')
        def landing():
            recent_items = Item.find_all(self.db, "date_reported DESC")[:3]
            # Check if photo files exist, set to None if not
            for item in recent_items:
                if item.photo_path:
                    photo_path = os.path.join(app.config['UPLOAD_FOLDER'], item.photo_path)
                    if not os.path.exists(photo_path):
                        item.photo_path = None
            return render_template('landingpage.html', recent_items=[item.to_dict() for item in recent_items])

        # ADMIN LOGIN (from integrated landing page)
        @app.route('/admin_login', methods=['POST'])
        def admin_login():
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            if username == 'admin' and password == '1234':
                session['logged_in'] = True
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('landing'))

        # HOME PAGE
        @app.route('/home')
        def home_page():
            search_query = request.args.get('search', '').strip()
            if search_query:
                query = """
                    SELECT * FROM items
                    WHERE name LIKE %s OR description LIKE %s OR location LIKE %s
                    ORDER BY date_reported DESC
                """
                like_query = f"%{search_query}%"
                self.db.execute(query, (like_query, like_query, like_query))
            else:
                self.db.execute("SELECT * FROM items ORDER BY date_reported DESC")
            return render_template('home.html', items=self.db.fetchall(), search_query=search_query)

        # DASHBOARD
        @app.route('/dashboard')
        def dashboard():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            self.db.execute("SELECT COUNT(*) AS total_lost FROM items WHERE status='Lost'")
            total_lost = self.db.fetchone()['total_lost']

            self.db.execute("SELECT COUNT(*) AS total_found FROM items WHERE status='Found'")
            total_found = self.db.fetchone()['total_found']

            self.db.execute("SELECT COUNT(*) AS total_claims FROM claims")
            total_claims = self.db.fetchone()['total_claims']

            self.db.execute("SELECT COUNT(*) AS pending_claims FROM claims WHERE status='Pending'")
            pending_claims = self.db.fetchone()['pending_claims']

            self.db.execute("SELECT * FROM items ORDER BY date_reported DESC LIMIT 5")
            recent_items = self.db.fetchall()

            self.db.execute("SELECT COUNT(*) AS new_items_today FROM items WHERE DATE(date_reported) = CURDATE()")
            new_items_today = self.db.fetchone()['new_items_today']

            self.db.execute("""
                SELECT COUNT(*) AS unclaimed_items
                FROM items
                WHERE date_reported < DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            """)
            unclaimed_items = self.db.fetchone()['unclaimed_items']

            # Fetch recent activities (last 10)
            self.db.execute("""
                SELECT 'item_reported' AS type, item_id AS id, name AS description, date_reported AS timestamp
                FROM items
                WHERE date_reported IS NOT NULL
                ORDER BY date_reported DESC LIMIT 5
            """)
            item_activities = self.db.fetchall()

            self.db.execute("""
                SELECT 'claim_made' AS type, claim_id AS id, CONCAT('Claim for ', item_name) AS description, date_reported AS timestamp
                FROM claims
                WHERE date_reported IS NOT NULL
                ORDER BY date_reported DESC LIMIT 5
            """)
            claim_activities = self.db.fetchall()

            # Combine and sort activities, ensuring timestamp is datetime
            activities = item_activities + claim_activities
            activities = [activity for activity in activities if activity['timestamp'] is not None]
            activities.sort(key=lambda x: x['timestamp'] if isinstance(x['timestamp'], datetime) else datetime.combine(x['timestamp'], datetime.min.time()) if hasattr(x['timestamp'], 'year') else datetime.now(), reverse=True)
            recent_activities = activities[:10]

            return render_template(
                'overbiew.html',
                total_lost=total_lost,
                total_found=total_found,
                total_claims=total_claims,
                pending_claims=pending_claims,
                recent_items=recent_items,
                new_items_today=new_items_today,
                unclaimed_items=unclaimed_items,
                recent_activities=recent_activities
            )

        # CLAIM PAGE
        @app.route('/claim')
        def claim():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            return render_template('claim.html')

        # REPORT PAGE
        @app.route('/report')
        def report():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            return render_template('report.html')

        # CLAIM MANAGEMENT PAGE
        @app.route('/claim-management')
        def claim_management():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            self.db.execute("SELECT * FROM claims ORDER BY date_reported DESC")
            claims = self.db.fetchall()
            return render_template('claim.html', claims=claims)

        # CLAIM DETAILS PAGE
        @app.route('/claim/<int:claim_id>')
        def claim_details(claim_id):
            self.db.execute("SELECT * FROM claims WHERE claim_id=%s", (claim_id,))
            claim = self.db.fetchone()
            if not claim:
                return "Claim not found", 404
            return render_template('claim_details.html', claim=claim)

        # REPORT ITEM PAGE
        @app.route('/report-item')
        def report_item():
            return render_template('report.html')

        # LOGOUT
        @app.route('/logout', methods=['POST'])
        def logout():
            session.clear()
            response = make_response(redirect(url_for('landing')))
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response

        # ITEM MANAGEMENT
        @app.route('/item-management')
        def item_management():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            self.db.execute("SELECT * FROM items ORDER BY date_reported DESC")
            return render_template('Item.html', items=self.db.fetchall())

        # SUBMIT ITEM
        @app.route('/submit', methods=['POST'])
        def submit_item():
            photo = request.files.get('photo')
            filename = None
            if photo and photo.filename:
                filename = f"{uuid.uuid4().hex}_{photo.filename}"
                photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            raw_status = request.form.get('status', '').strip().lower()
            if raw_status in ['lost', 'found']:
                status = raw_status.capitalize()
            else:
                return jsonify({"error": f"Invalid status: {raw_status}"}), 400

            category = request.form.get('category', '')

            date_reported = request.form.get('date_reported') or datetime.now().strftime('%Y-%m-%d')

            # Insert category (type) and status (Lost/Found)
            self.db.execute("""
                INSERT INTO items
                (name, category, status, date_reported, description, reported_by, reporter_type, photo_path, location, officer_name, organization, organization_email, organization_office_address)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                request.form.get('item_name', 'Unnamed Item'),
                category,
                status,
                date_reported,
                request.form.get('description', ''),
                request.form.get('reported_by', 'Anonymous'),
                request.form.get('reporter_type', 'Other'),
                filename,
                request.form.get('location', ''),
                request.form.get('officer_name', ''),
                request.form.get('organization', ''),
                request.form.get('organization_email', ''),
                request.form.get('organization_office_address', '')
            ))

            # Emit real-time update
            # self.socketio.emit('item_updated', {'action': 'reported', 'item_id': self.db.get_cursor().lastrowid})

            return redirect(url_for('report'))

        # UPDATE ITEM
        @app.route('/update-item', methods=['POST'])
        def update_item():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            item_id = request.form['item_id']

            photo = request.files.get('photo')
            if photo and photo.filename:
                filename = f"{uuid.uuid4().hex}_{photo.filename}"
                photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                self.db.execute("UPDATE items SET photo_path=%s WHERE item_id=%s", (filename, item_id))

            raw_status = request.form.get('status', '').strip().lower()
            if raw_status in ['lost', 'found']:
                status = raw_status.capitalize()
            else:
                return jsonify({"error": f"Invalid status: {raw_status}"}), 400

            category = request.form.get('category', '')

            self.db.execute("""
                UPDATE items
                SET name=%s, category=%s, status=%s, description=%s, date_reported=%s, reported_by=%s, reporter_type=%s, photo_path=%s, location=%s, officer_name=%s, organization=%s, organization_email=%s, organization_office_address=%s
                WHERE item_id=%s
            """, (
                request.form['name'],
                category,
                status,
                request.form['description'],
                request.form['date_reported'],
                request.form.get('reported_by', 'Anonymous'),
                request.form.get('reporter_type', 'Other'),
                filename if photo and photo.filename else request.form.get('photo_path', ''),
                request.form.get('location', ''),
                request.form.get('officer_name', ''),
                request.form.get('organization', ''),
                request.form.get('organization_email', ''),
                request.form.get('organization_office_address', ''),
                item_id
            ))

            # Emit real-time update
            self.socketio.emit('item_updated', {'action': 'updated', 'item_id': item_id})

            return redirect(url_for('item_management'))

        # DELETE ITEM
        @app.route('/delete-item', methods=['POST'])
        def delete_item():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            item_id = request.form['item_id']

            # First, delete any associated claims for this item
            self.db.execute("DELETE FROM claims WHERE item_id=%s", (item_id,))

            # Then delete the item itself
            self.db.execute("DELETE FROM items WHERE item_id=%s", (item_id,))

            # Emit real-time update
            self.socketio.emit('item_updated', {'action': 'deleted', 'item_id': item_id})

            return redirect(url_for('item_management'))

        # DELETE CLAIM
        @app.route('/delete-claim', methods=['POST'])
        def delete_claim():
            if 'logged_in' not in session:
                return redirect(url_for('landing'))
            self.db.execute("DELETE FROM claims WHERE claim_id=%s", (request.form['claim_id'],))
            return redirect(url_for('claim_management'))

        # DELETE CLAIM PAGE
        @app.route('/claim/delete/<int:claim_id>')
        def delete_claim_page(claim_id):
            self.db.execute("SELECT * FROM claims WHERE claim_id=%s", (claim_id,))
            claim = self.db.fetchone()
            if not claim:
                return "Claim not found", 404
            return render_template('delete_claim.html', claim=claim)

        # EDIT CLAIM PAGE
        @app.route('/claim/edit/<int:claim_id>')
        def edit_claim_page(claim_id):
            self.db.execute("SELECT * FROM claims WHERE claim_id=%s", (claim_id,))
            claim = self.db.fetchone()
            if not claim:
                return "Claim not found", 404
            return render_template('edit_claim.html', claim=claim)

        # UPDATE CLAIM
        @app.route('/update-claim', methods=['POST'])
        def update_claim():
            claim_id = request.form['claim_id']

            raw_status = request.form.get('status', '').strip().lower()
            if raw_status in ['pending', 'claimed']:
                status = raw_status.capitalize()
            else:
                return jsonify({"error": f"Invalid status: {raw_status}"}), 400

            self.db.execute("""
                UPDATE claims
                SET claimant_name=%s, student_id=%s, officer_name=%s, notes=%s, status=%s
                WHERE claim_id=%s
            """, (
                request.form['claimant_name'],
                request.form['student_id'],
                request.form['officer_name'],
                request.form.get('notes', ''),
                status,
                claim_id
            ))
            return redirect(url_for('claim_management'))

        # CLAIM ITEM
        @app.route('/claim-item', methods=['POST'])
        def claim_item():
            item_id = request.form['item_id']
            self.db.execute("SELECT * FROM items WHERE item_id=%s", (item_id,))
            item = self.db.fetchone()
            if not item:
                return jsonify({"error": "Item not found"}), 404

            self.db.execute("""
                INSERT INTO claims
                (item_id, item_name, category, description, reported_by, date_reported,
                 officer_name, notes, claimant_name, student_id, status, claim_completed)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                item['item_id'],
                item['name'],
                item['category'],
                item['description'],
                item['reported_by'],
                item['date_reported'],
                request.form['officer_name'],
                request.form.get('notes', ''),
                request.form['claimant_name'],
                request.form['student_id'],
                'Pending',
                None
            ))

            return jsonify({"status": "success"})

        # APPROVE CLAIM
        @app.route('/approve-claim', methods=['POST'])
        def approve_claim():
            claim_id = request.form['claim_id']
            self.db.execute("""
                UPDATE claims
                SET status='Claimed', claim_completed=%s
                WHERE claim_id=%s
            """, (datetime.now(), claim_id))

            self.db.execute("SELECT item_id FROM claims WHERE claim_id=%s", (claim_id,))
            row = self.db.fetchone()
            if row and row.get('item_id'):
                # Mark item status as Found when claim approved
                self.db.execute("UPDATE items SET status='Found' WHERE item_id=%s", (row['item_id'],))

                # Emit real-time update for the item status change
                self.socketio.emit('item_updated', {'action': 'claimed', 'item_id': row['item_id']})

            return jsonify({"status": "success"})

        # ADD CLAIM
        @app.route('/add-claim', methods=['POST'])
        def add_claim():
            claimant_name = request.form.get('claimant_name')
            student_id = request.form.get('student_id')
            item_id = request.form.get('item_id')  # Get selected item_id from form

            if not item_id:
                return jsonify({"error": "No item selected"}), 400

            try:
                item_id = int(item_id)
            except ValueError:
                return jsonify({"error": "Invalid item ID"}), 400

            self.db.execute("SELECT * FROM items WHERE item_id=%s", (item_id,))
            item = self.db.fetchone()
            if not item:
                return jsonify({"error": "Item not found"}), 404

            self.db.execute("""
                INSERT INTO claims
                (item_id, item_name, category, description, reported_by, date_reported,
                 officer_name, notes, claimant_name, student_id, status, claim_completed)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                item['item_id'],
                item['name'],
                item['category'],
                item['description'],
                item['reported_by'],
                item['date_reported'],
                'Admin',  # Default officer
                'Added via modal',
                claimant_name,
                student_id,
                'Pending',
                None
            ))

            return jsonify({"status": "success"})

        # EDIT ITEM PAGE
        @app.route('/item/edit/<int:item_id>')
        def edit_item(item_id):
            self.db.execute("SELECT * FROM items WHERE item_id=%s", (item_id,))
            item = self.db.fetchone()
            if not item:
                return "Item not found", 404
            return render_template('edit_item.html', item=item)

        # DELETE ITEM PAGE
        @app.route('/item/delete/<int:item_id>')
        def delete_item_page(item_id):
            self.db.execute("SELECT * FROM items WHERE item_id=%s", (item_id,))
            item = self.db.fetchone()
            if not item:
                return "Item not found", 404
            return render_template('delete_item.html', item=item)

        # GET ITEM DETAILS (for AJAX)
        @app.route('/get-item/<int:item_id>')
        def get_item(item_id):
            self.db.execute("SELECT * FROM items WHERE item_id=%s", (item_id,))
            item = self.db.fetchone()
            if not item:
                return jsonify({"error": "Item not found"}), 404
            return jsonify({
                "item_id": item['item_id'],
                "name": item['name'],
                "category": item['category'],
                "status": item['status'],
                "date_reported": item['date_reported'],
                "location": item['location'],
                "description": item['description'],
                "reported_by": item['reported_by'],
                "reporter_type": item.get('reporter_type', 'Other'),
                "photo_path": item['photo_path'],
                "organization": item['organization'],
                "organization_email": item['organization_email'],
                "organization_office_address": item['organization_office_address']
            })

        # GET ALL ITEMS (for dropdown)
        @app.route('/get-all-items')
        def get_all_items():
            self.db.execute("SELECT item_id, name, category, reported_by, reporter_type FROM items ORDER BY name")
            items = self.db.fetchall()
            return jsonify(items)

        # GET CLAIM DETAILS (for AJAX)
        @app.route('/get-claim/<int:claim_id>')
        def get_claim(claim_id):
            print(f"Getting claim {claim_id}")
            self.db.execute("SELECT * FROM claims WHERE claim_id=%s", (claim_id,))
            claim = self.db.fetchone()
            print(f"Claim found: {claim}")
            if not claim:
                return jsonify({"error": "Claim not found"}), 404
            return jsonify({
                "claim_id": claim['claim_id'],
                "item_id": claim['item_id'],
                "item_name": claim['item_name'],
                "category": claim['category'],
                "description": claim['description'],
                "reported_by": claim['reported_by'],
                "date_reported": claim['date_reported'],
                "officer_name": claim['officer_name'],
                "notes": claim['notes'],
                "claimant_name": claim['claimant_name'],
                "student_id": claim['student_id'],
                "status": claim['status'],
                "claim_completed": claim['claim_completed']
            })

        # GET CLAIM ACTIVITY LOG (for AJAX)
        @app.route('/get-claim-log/<int:claim_id>')
        def get_claim_log(claim_id):
            print(f"Getting activity log for claim {claim_id}")
            self.db.execute("SELECT * FROM claims WHERE claim_id=%s", (claim_id,))
            claim = self.db.fetchone()
            if not claim:
                return jsonify({"error": "Claim not found"}), 404

            # Create activity log entries for this claim
            activities = []

            # Claim creation activity
            if claim['date_reported']:
                activities.append({
                    "type": "claim_created",
                    "description": f"Claim submitted for {claim['item_name']} by {claim['claimant_name']}",
                    "timestamp": claim['date_reported'],
                    "details": f"Student ID: {claim['student_id']}, Officer: {claim['officer_name']}"
                })

            # Claim status changes (simulated based on current status)
            if claim['status'] == 'Claimed' and claim['claim_completed']:
                activities.append({
                    "type": "claim_approved",
                    "description": f"Claim approved for {claim['item_name']}",
                    "timestamp": claim['claim_completed'],
                    "details": f"Approved by officer {claim['officer_name']}"
                })

            # Sort activities by timestamp (most recent first)
            activities.sort(key=lambda x: x['timestamp'] if x['timestamp'] else datetime.now(), reverse=True)

            return jsonify({
                "claim_id": claim_id,
                "item_name": claim['item_name'],
                "activities": activities
            })

    # -----------------------------
    # SOCKET.IO EVENTS
    # -----------------------------
    def register_socket_events(self):
        socketio = self.socketio

        @socketio.on('connect')
        def handle_connect():
            print('Client connected')

        @socketio.on('disconnect')
        def handle_disconnect():
            print('Client disconnected')

        @socketio.on('join_home')
        def handle_join_home():
            print('Client joined home page')

        @socketio.on('join_item_management')
        def handle_join_item_management():
            print('Client joined item management')

    # RUN
    def run(self, debug=False, port=5001):
        import os
        os.environ.pop('FLASK_RUN_PORT', None)
        os.environ['FLASK_ENV'] = 'production'
        self.app.config['PORT'] = port
        self.socketio.run(self.app, host='127.0.0.1', debug=debug, port=port, use_reloader=False)


if __name__ == '__main__':
    LostAndFoundApp().run(port=5003)
