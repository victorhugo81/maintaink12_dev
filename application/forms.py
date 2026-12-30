from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, SelectMultipleField, TextAreaField, FieldList, FormField, BooleanField, RadioField, DateTimeField, IntegerField, DateField, DecimalField
from decimal import Decimal
from wtforms.validators import DataRequired, InputRequired, Email, Length, Optional, NumberRange, ValidationError
from wtforms.widgets import ListWidget, CheckboxInput, HiddenInput
from flask_wtf.file import FileField, FileRequired, FileAllowed
from datetime import datetime

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign in')


class UserForm(FlaskForm):
    first_name = StringField('First name', validators=[DataRequired()])
    middle_name = StringField('Middle name', validators=[Optional()])
    last_name = StringField('Last name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    role_id = SelectField('Role', coerce=int, choices=[], validators=[DataRequired()])
    site_id = SelectField('Site', coerce=int, choices=[], validators=[DataRequired()])
    rm_num = StringField('Room', validators=[Optional()])
    status = SelectField('Status',
        choices=[('Active', 'Active'), ('Inactive', 'Inactive')],
        validators=[DataRequired()]    )
    password = PasswordField('New password', validators=[Optional(), Length(min=12)])
    submit = SubmitField('Save user')


class RoleForm(FlaskForm):
    role_name = StringField('Role name', validators=[DataRequired()])
    submit = SubmitField('Save role')


class SiteForm(FlaskForm):
    site_name = StringField('Site name', validators=[DataRequired()])
    site_acronyms = StringField('Site acronym', validators=[DataRequired()])
    site_code = StringField('Site code', validators=[DataRequired()])
    site_cds = StringField('CDS code', validators=[DataRequired()])
    site_address = StringField('Site address', validators=[DataRequired()])
    site_city = StringField('City', validators=[Optional(), Length(max=100)])
    site_state = StringField('State', validators=[Optional(), Length(max=50)])
    site_zip = StringField('ZIP code', validators=[Optional(), Length(max=20)])
    site_type = StringField('Site type', validators=[DataRequired()])
    principal_first_name = StringField('Principal first name', validators=[Optional(), Length(max=100)])
    principal_last_name = StringField('Principal last name', validators=[Optional(), Length(max=100)])
    principal_email = StringField('Principal email', validators=[Optional(), Email(), Length(max=255)])
    principal_phone = StringField('Principal phone', validators=[Optional(), Length(max=30)])
    submit = SubmitField('Save site')


class NotificationForm(FlaskForm):
    msg_name = StringField('Message name', validators=[DataRequired()])
    msg_content = TextAreaField('Message', validators=[DataRequired()])
    msg_status = RadioField('Status', choices=[('active', 'Active'), ('inactive', 'Inactive')], default='inactive', validators=[DataRequired()])
    submit = SubmitField('Save announcement')


class OrganizationForm(FlaskForm):
    organization_name = StringField('Organization name', validators=[DataRequired()])
    site_version = StringField('Site version', validators=[DataRequired()])
    submit = SubmitField('Save settings')


class EmailConfigForm(FlaskForm):
    mail_server = StringField('SMTP server', validators=[Optional()])
    mail_port = IntegerField('SMTP port', validators=[Optional()])
    mail_use_tls = BooleanField('Use TLS (STARTTLS)')
    mail_use_ssl = BooleanField('Use SSL')
    mail_username = StringField('Username / email', validators=[Optional()])
    mail_password = PasswordField('Password', validators=[Optional()])
    mail_default_sender = StringField('Default sender email', validators=[Optional(), Email()])
    submit_email = SubmitField('Save email settings')


class FacilityForm(FlaskForm):
    site_id = SelectField('Site', coerce=int, choices=[], validators=[DataRequired()])
    name = StringField('Facility name', validators=[DataRequired(), Length(max=150)])
    facility_type = StringField('Facility type', validators=[Optional(), Length(max=100)])
    building_code = StringField('Building code', validators=[Optional(), Length(max=50)])
    address = StringField('Address', validators=[Optional(), Length(max=255)])
    year_built = IntegerField('Year built', validators=[Optional()])
    square_footage = IntegerField('Square footage', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    attachment = FileField('Attach photo/document')
    # Only rendered on edit_facility.html — add_facility.html leaves new
    # facilities at the column default (Active) by never touching this field.
    is_active = BooleanField('Active')
    submit = SubmitField('Save facility')


class FloorForm(FlaskForm):
    name = StringField('Floor name', validators=[DataRequired(), Length(max=100)])
    sort_order = IntegerField('Sort order', validators=[Optional()], default=0)
    submit = SubmitField('Add floor')


class RoomForm(FlaskForm):
    facility_id = SelectField('Facility', coerce=int, choices=[], validators=[DataRequired()])
    floor_id = SelectField('Floor', coerce=int, choices=[], validators=[Optional()])
    room_number = StringField('Room number', validators=[DataRequired(), Length(max=50)])
    room_name = StringField('Room name', validators=[Optional(), Length(max=150)])
    room_type = StringField('Room type', validators=[Optional(), Length(max=100)])
    capacity = IntegerField('Capacity', validators=[Optional()])
    square_footage = IntegerField('Square footage', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    attachment = FileField('Attach photo/document')
    # Only rendered on edit_room.html — see FacilityForm.is_active.
    is_active = BooleanField('Active')
    submit = SubmitField('Save room')


class AssetTypeForm(FlaskForm):
    name = StringField('Type name', validators=[DataRequired(), Length(max=100)])
    category = StringField('Category', validators=[Optional(), Length(max=100)])
    expected_life_years = IntegerField('Expected Life (years)', validators=[Optional(), NumberRange(min=0)])
    description = TextAreaField('Description', validators=[Optional()])
    is_active = BooleanField('Active')
    submit = SubmitField('Save asset type')


class AssetForm(FlaskForm):
    facility_id = SelectField('Facility', coerce=int, choices=[], validators=[DataRequired()])
    room_id = SelectField('Room', coerce=int, choices=[], validators=[Optional()])
    asset_type_id = SelectField('Asset type', coerce=int, choices=[], validators=[DataRequired()])
    asset_tag = StringField('Asset tag', validators=[DataRequired(), Length(max=50)])
    name = StringField('Asset name', validators=[DataRequired(), Length(max=150)])
    manufacturer = StringField('Manufacturer', validators=[Optional(), Length(max=100)])
    model_number = StringField('Model number', validators=[Optional(), Length(max=100)])
    serial_number = StringField('Serial number', validators=[Optional(), Length(max=100)])
    install_date = DateField('Install date', validators=[Optional()])
    purchase_date = DateField('Purchase date', validators=[Optional()])
    purchase_cost = DecimalField('Purchase cost', places=2, validators=[Optional(), NumberRange(min=0)])
    warranty_expiration = DateField('Warranty expiration', validators=[Optional()])
    expected_life_years = IntegerField('Expected Life (years)', validators=[Optional(), NumberRange(min=0)])
    project_id = SelectField('Capital Project (optional)', coerce=int, choices=[], validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    attachment = FileField('Attach photo/document')
    # Only rendered on edit_asset.html — see FacilityForm.is_active.
    is_active = BooleanField('Active')
    submit = SubmitField('Save asset')


class PriorityForm(FlaskForm):
    name = StringField('Priority name', validators=[DataRequired(), Length(max=50)])
    description = StringField('Description', validators=[Optional(), Length(max=255)])
    sort_order = IntegerField('Sort Order (1 = most urgent)', validators=[Optional(), NumberRange(min=0)], default=0)
    color = SelectField('Badge color', choices=[
        ('danger', 'Red'), ('warning', 'Amber'), ('info', 'Blue'), ('primary', 'Navy'), ('secondary', 'Gray')
    ], default='secondary')
    is_active = BooleanField('Active')
    submit = SubmitField('Save priority')


class CategoryForm(FlaskForm):
    name = StringField('Category name', validators=[DataRequired(), Length(max=100)])
    sort_order = IntegerField('Sort order', validators=[Optional(), NumberRange(min=0)], default=0)
    is_active = BooleanField('Active')
    submit = SubmitField('Save category')


class SubcategoryForm(FlaskForm):
    name = StringField('Subcategory name', validators=[DataRequired(), Length(max=100)])
    submit = SubmitField('Add subcategory')


class WorkOrderRequestForm(FlaskForm):
    """The requester-facing 'what / where / type / urgency / description / photo' flow."""
    title = StringField('What is the problem?', validators=[DataRequired(), Length(max=200)])
    site_id = SelectField('School or site', coerce=int, choices=[], validators=[DataRequired()])
    facility_id = SelectField('Building', coerce=int, choices=[], validators=[DataRequired()])
    room_id = SelectField('Room', coerce=int, choices=[], validators=[Optional()])
    asset_id = IntegerField('Asset', widget=HiddenInput(), validators=[Optional()])  # from a scanned label
    category_id = SelectField('Type of problem', coerce=int, choices=[], validators=[DataRequired('Choose the type of problem.')])
    priority_id = SelectField('How urgent is it?', coerce=int, choices=[], validators=[DataRequired()])
    description = TextAreaField('More details', validators=[Optional()])
    attachment = FileField('Photo (optional)')
    submit = SubmitField('Send request')


class WorkOrderForm(FlaskForm):
    """Staff-facing full work order form (create Manual work orders, edit any)."""
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Optional()])
    site_id = SelectField('Site', coerce=int, choices=[], validators=[DataRequired()])
    facility_id = SelectField('Facility', coerce=int, choices=[], validators=[Optional()])
    room_id = SelectField('Room', coerce=int, choices=[], validators=[Optional()])
    asset_id = SelectField('Asset', coerce=int, choices=[], validators=[Optional()])
    category_id = SelectField('Category', coerce=int, choices=[], validators=[DataRequired()])
    subcategory_id = SelectField('Subcategory', coerce=int, choices=[], validators=[Optional()])
    priority_id = SelectField('Priority', coerce=int, choices=[], validators=[DataRequired()])
    assigned_to_id = SelectField('Assign to', coerce=int, choices=[], validators=[Optional()])
    assigned_team = StringField('Team', validators=[Optional(), Length(max=100)])
    vendor_id = SelectField('Vendor', coerce=int, choices=[], validators=[Optional()])
    project_id = SelectField('Capital Project (optional)', coerce=int, choices=[], validators=[Optional()])
    scheduled_date = DateField('Scheduled date', validators=[Optional()])
    due_date = DateField('Due date', validators=[Optional()])
    estimated_cost = DecimalField('Estimated cost', places=2, validators=[Optional(), NumberRange(min=0)])
    actual_cost = DecimalField('Actual cost', places=2, validators=[Optional(), NumberRange(min=0)])
    resolution = TextAreaField('Resolution', validators=[Optional()])
    attachment = FileField('Attach photo/document')
    submit = SubmitField('Save work order')


class WorkOrderStatusForm(FlaskForm):
    new_status = SelectField('New status', choices=[], validators=[DataRequired()])
    note = StringField('Note', validators=[Optional(), Length(max=255)])
    completed_at = DateField('Completion date', validators=[Optional()])
    resolution = TextAreaField('Resolution', validators=[Optional()])
    submit = SubmitField('Update status')


class WorkOrderCommentForm(FlaskForm):
    content = TextAreaField('Comment', validators=[DataRequired()])
    is_internal = BooleanField('Internal: only maintenance staff can see this')
    submit = SubmitField('Post comment')


class MaintenancePlanForm(FlaskForm):
    name = StringField('Plan name', validators=[DataRequired(), Length(max=150)])
    asset_id = SelectField('Specific asset', coerce=int, choices=[], validators=[Optional()])
    asset_type_id = SelectField('Or: every asset of type', coerce=int, choices=[], validators=[Optional()])
    frequency = SelectField('Frequency', choices=[], validators=[DataRequired()])
    custom_interval_days = IntegerField('Custom Interval (days)', validators=[Optional(), NumberRange(min=1)])
    start_date = DateField('First Due Date (optional)', validators=[Optional()])
    meter_kind = SelectField('Also by meter', choices=[], validators=[Optional()])
    meter_interval = DecimalField('Every', places=1, validators=[Optional(), NumberRange(min=Decimal('0.1'), max=9999999)])
    category_id = SelectField('Category', coerce=int, choices=[], validators=[DataRequired()])
    priority_id = SelectField('Priority', coerce=int, choices=[], validators=[DataRequired()])
    assigned_to_id = SelectField('Assign to', coerce=int, choices=[], validators=[Optional()])
    assigned_team = StringField('Team', validators=[Optional(), Length(max=100)])
    description = TextAreaField('Instructions', validators=[Optional()])
    is_active = BooleanField('Active')
    submit = SubmitField('Save plan')


class MaintenanceChecklistItemForm(FlaskForm):
    task = StringField('Checklist task', validators=[DataRequired(), Length(max=255)])
    sort_order = IntegerField('Sort order', validators=[Optional()], default=0)
    submit = SubmitField('Add item')


class InspectionTemplateForm(FlaskForm):
    name = StringField('Template name', validators=[DataRequired(), Length(max=150)])
    description = TextAreaField('Description', validators=[Optional()])
    category_id = SelectField('Category (for generated work orders)', coerce=int, choices=[], validators=[DataRequired()])
    priority_id = SelectField('Priority (for generated work orders)', coerce=int, choices=[], validators=[DataRequired()])
    is_active = BooleanField('Active')
    submit = SubmitField('Save template')


class InspectionItemForm(FlaskForm):
    question = StringField('Checklist question', validators=[DataRequired(), Length(max=255)])
    sort_order = IntegerField('Sort order', validators=[Optional()], default=0)
    submit = SubmitField('Add item')


class InspectionQuestionPresetForm(FlaskForm):
    category = StringField('Category', validators=[DataRequired(), Length(max=100)],
                            render_kw={'placeholder': 'e.g. Electrical'})
    question = StringField('Question', validators=[DataRequired(), Length(max=255)],
                            render_kw={'placeholder': 'e.g. Outlets and switches in good condition?'})
    sort_order = IntegerField('Sort order', validators=[Optional(), NumberRange(min=0)], default=0)
    submit = SubmitField('Add preset question')


class InspectionForm(FlaskForm):
    template_id = SelectField('Template', coerce=int, choices=[], validators=[DataRequired()])
    site_id = SelectField('Site', coerce=int, choices=[], validators=[Optional()])
    facility_id = SelectField('Facility', coerce=int, choices=[], validators=[Optional()])
    room_ids = SelectMultipleField('Rooms', coerce=int, choices=[], validators=[Optional()],
                                    option_widget=CheckboxInput(), widget=ListWidget(prefix_label=False))
    asset_id = SelectField('Asset', coerce=int, choices=[], validators=[Optional()])
    due_date = DateField('Due date', validators=[DataRequired()])
    inspector_id = SelectField('Inspector', coerce=int, choices=[], validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Schedule inspection')


class InspectionResultItemForm(FlaskForm):
    """One row of the results checklist — subform, not posted standalone."""
    result = RadioField('Result', choices=[(r, r) for r in ('Pass', 'Fail', 'Needs Attention', 'N/A')], validators=[DataRequired()])
    notes = StringField('Notes', validators=[Optional(), Length(max=255)])


class InspectionResultsForm(FlaskForm):
    items = FieldList(FormField(InspectionResultItemForm))
    generate_work_order = BooleanField('Generate a work order for any failed items', default=True)
    submit = SubmitField('Submit inspection results')


class InspectionCycleForm(FlaskForm):
    name = StringField('Cycle name', validators=[DataRequired(), Length(max=150)],
                        render_kw={'placeholder': 'e.g. 2026-27 Summer Inspection'})
    start_date = DateField('Start date', validators=[Optional()])
    end_date = DateField('End date', validators=[Optional()])
    is_active = BooleanField('Active (selectable for new walkthroughs)', default=True)
    submit = SubmitField('Save cycle')


class StartWalkthroughForm(FlaskForm):
    site_id = SelectField('School / site', coerce=int, choices=[], validators=[DataRequired()])
    facility_id = SelectField('School / building', coerce=int, choices=[], validators=[DataRequired()])
    cycle_id = SelectField('Inspection cycle', coerce=int, choices=[], validators=[DataRequired()])
    template_id = SelectField('Checklist template', coerce=int, choices=[], validators=[DataRequired()])
    submit = SubmitField('Start walkthrough')


class ProjectForm(FlaskForm):
    site_id = SelectField('Site', coerce=int, choices=[], validators=[DataRequired()])
    name = StringField('Project name', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Optional()])
    status = SelectField('Status', choices=[])
    budget = DecimalField('Budget', places=2, validators=[Optional(), NumberRange(min=0)])
    start_date = DateField('Start date', validators=[Optional()])
    target_end_date = DateField('Target end date', validators=[Optional()])
    actual_end_date = DateField('Actual end date', validators=[Optional()])
    submit = SubmitField('Save project')


class ProjectTaskForm(FlaskForm):
    name = StringField('Task name', validators=[DataRequired(), Length(max=200)])
    description = StringField('Description', validators=[Optional(), Length(max=255)])
    assigned_to_id = SelectField('Assign to', coerce=int, choices=[], validators=[Optional()])
    start_date = DateField('Start date', validators=[Optional()])
    due_date = DateField('Due date', validators=[Optional()])
    percent_complete = IntegerField('% Complete', validators=[Optional(), NumberRange(min=0, max=100)], default=0)
    is_milestone = BooleanField('Milestone')
    # Only rendered/applied on the edit page — add_project_task() leaves the
    # model's 'Not Started' default alone, matching today's behavior exactly.
    status = SelectField('Status', choices=[], validators=[Optional()])
    sort_order = IntegerField('Sort order', validators=[Optional()], default=0)
    submit = SubmitField('Add task')


class ProjectTaskDependencyForm(FlaskForm):
    predecessor_id = SelectField('Predecessor (must finish first)', coerce=int, choices=[], validators=[DataRequired()])
    successor_id = SelectField('Successor (starts after)', coerce=int, choices=[], validators=[DataRequired()])
    lag_days = IntegerField('Lag (days)', validators=[Optional(), NumberRange(min=0)], default=0)
    submit = SubmitField('Add dependency')


class ProjectCostForm(FlaskForm):
    description = StringField('Description', validators=[DataRequired(), Length(max=200)])
    cost_type = SelectField('Cost type', choices=[(t, t) for t in ('Design', 'Permit', 'Labor', 'Material', 'Contingency', 'Other')])
    amount = DecimalField('Amount', places=2, validators=[DataRequired(), NumberRange(min=0)])
    vendor_id = SelectField('Vendor (optional)', coerce=int, choices=[], validators=[Optional()])
    incurred_date = DateField('Date incurred', validators=[Optional()])
    notes = StringField('Notes', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Add cost')


class ProjectVendorForm(FlaskForm):
    vendor_id = SelectField('Vendor', coerce=int, choices=[], validators=[DataRequired()])
    submit = SubmitField('Add vendor')


class AssetRiskFieldsForm(FlaskForm):
    """
    A small standalone form for setting Asset.safety_impact /
    operational_importance — the two Risk Score factors that have to be
    entered by an admin, not derived. -1 ("Not Assessed") is a sentinel the
    route converts to Python None — distinct from 0 ("None"), which is a
    real assessment ("we looked, this asset has no safety role"). Collapsing
    those two into one choice would make "never assessed" indistinguishable
    from "assessed as zero risk", silently excluding a real 0 from nothing
    and including an unassessed asset as if it were known-safe.
    """
    safety_impact = SelectField('Safety impact', coerce=int, choices=[
        (-1, '-- Not Assessed --'), (0, 'None'), (25, 'Low'), (50, 'Medium'), (75, 'High'), (100, 'Critical'),
    ])
    operational_importance = SelectField('Operational importance', coerce=int, choices=[
        (-1, '-- Not Assessed --'), (0, 'None'), (25, 'Low'), (50, 'Medium'), (75, 'High'), (100, 'Critical'),
    ])
    submit = SubmitField('Save risk factors')


class WorkOrderLaborForm(FlaskForm):
    technician_id = SelectField('Technician', coerce=int, choices=[], validators=[DataRequired()])
    start_time = DateTimeField('Start Time (optional)', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    end_time = DateTimeField('End Time (optional)', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    labor_hours = DecimalField('Labor Hours (auto-filled from start/end if both given)', places=2,
                               validators=[Optional(), NumberRange(min=0)])
    labor_type = SelectField('Labor type', choices=[(t, t) for t in ('Regular', 'Overtime', 'Emergency', 'Contractor')])
    hourly_rate = DecimalField('Hourly rate', places=2, validators=[Optional(), NumberRange(min=0)])
    notes = StringField('Notes', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Add labor entry')


class WorkOrderMaterialForm(FlaskForm):
    description = StringField('Material / part', validators=[DataRequired(), Length(max=200)])
    quantity = DecimalField('Quantity', places=2, default=1, validators=[DataRequired(), NumberRange(min=0)])
    unit_cost = DecimalField('Unit cost', places=2, default=0, validators=[DataRequired(), NumberRange(min=0)])
    vendor_id = SelectField('Vendor (optional)', coerce=int, choices=[], validators=[Optional()])
    notes = StringField('Notes', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Add material')


class CostRecordForm(FlaskForm):
    """vendor_cost/other_cost are the only CostRecord fields entered directly — labor_cost
    and material_cost are always derived from the WorkOrderLabor/WorkOrderMaterial entries."""
    vendor_cost = DecimalField('Vendor cost', places=2, validators=[Optional(), NumberRange(min=0)])
    other_cost = DecimalField('Other expenses', places=2, validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField('Save cost adjustments')


class VendorForm(FlaskForm):
    name = StringField('Vendor name', validators=[DataRequired(), Length(max=150)])
    contact_name = StringField('Contact name', validators=[Optional(), Length(max=100)])
    phone = StringField('Phone', validators=[Optional(), Length(max=30)])
    email = StringField('Email', validators=[Optional(), Email(), Length(max=255)])
    address = StringField('Address', validators=[Optional(), Length(max=255)])
    contract_start_date = DateField('Contract start', validators=[Optional()])
    contract_end_date = DateField('Contract end', validators=[Optional()])
    insurance_expiration = DateField('Insurance expiration', validators=[Optional()])
    license_expiration = DateField('License expiration', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    is_active = BooleanField('Active')
    submit = SubmitField('Save vendor')


class AssetConditionForm(FlaskForm):
    assessed_at = DateField('Assessment date', validators=[DataRequired()])
    score = IntegerField('Condition Score (0-100)', validators=[DataRequired(), NumberRange(min=0, max=100)])
    reason = StringField('Reason for assessment', validators=[Optional(), Length(max=255)])
    recommended_action = StringField('Recommended action', validators=[Optional(), Length(max=255)])
    notes = TextAreaField('Notes', validators=[Optional()])
    photo = FileField('Photo')
    submit = SubmitField('Record assessment')


class SLARuleForm(FlaskForm):
    response_hours = IntegerField('Response Target (hours)', validators=[DataRequired(), NumberRange(min=1)])
    resolution_hours = IntegerField('Resolution Target (hours)', validators=[DataRequired(), NumberRange(min=1)])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save target')


class NotificationPreferenceForm(FlaskForm):
    pm_due = BooleanField('Preventive maintenance due today')
    pm_overdue = BooleanField('Preventive maintenance overdue')
    inspection_due = BooleanField('Inspection due today')
    inspection_failed = BooleanField('Inspection failed an item')
    vendor_contract_expiring = BooleanField('Vendor contract expiring/expired')
    asset_warranty_expiring = BooleanField('Asset warranty expiring/expired')
    sla_warning = BooleanField('Work order approaching its SLA deadline')
    sla_breach = BooleanField('Work order missed its SLA deadline')
    low_stock = BooleanField('Part at or below its minimum stock')
    submit = SubmitField('Save notification preferences')


class MeterReadingForm(FlaskForm):
    kind = SelectField('Meter', choices=[], validators=[DataRequired()])
    value = DecimalField('Reading', places=1, validators=[InputRequired(), NumberRange(min=0, max=99999999)])
    note = StringField('Note (optional)', validators=[Optional(), Length(max=255)])
    is_reset = BooleanField('The meter was replaced or started over')
    submit = SubmitField('Save reading')


class PartForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=150)], render_kw={'placeholder': 'Air filter 20x25x1'})
    part_number = StringField('Part number', validators=[DataRequired(), Length(max=50)])
    unit = StringField('Counted in', validators=[DataRequired(), Length(max=20)], default='each')
    unit_cost = DecimalField('Cost per unit', places=2, validators=[Optional(), NumberRange(min=0, max=999999)], default=0)
    vendor_id = SelectField('Preferred vendor', coerce=int, choices=[], validators=[Optional()])
    description = TextAreaField('Description', validators=[Optional()])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save part')


class StockChangeForm(FlaskForm):
    """One form for the four ways stock changes by hand."""
    action = SelectField('What happened?', choices=[('receive', 'Received more'), ('count', 'Counted the shelf'),
                                                    ('move', 'Moved to another place')], validators=[DataRequired()])
    location_id = SelectField('Where', coerce=int, choices=[], validators=[DataRequired()])
    to_location_id = SelectField('Moved to', coerce=int, choices=[], validators=[Optional()])
    quantity = DecimalField('Quantity', places=2, validators=[InputRequired(), NumberRange(min=0, max=999999)])
    min_level = DecimalField('Warn at (optional)', places=2, validators=[Optional(), NumberRange(min=0, max=999999)])
    note = StringField('Note (optional)', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Update stock')


class StockLocationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=100)], render_kw={'placeholder': 'Main storeroom, Van 2'})
    site_id = SelectField('Site', coerce=int, choices=[], validators=[Optional()])
    submit = SubmitField('Add location')


class UsePartForm(FlaskForm):
    stock_id = SelectField('Part from stock', coerce=int, choices=[], validators=[DataRequired()])
    quantity = DecimalField('Quantity', places=2, validators=[InputRequired(), NumberRange(min=Decimal('0.01'), max=999999)], default=1)
    submit = SubmitField('Use part')


class SchoolClosureForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=150)], render_kw={'placeholder': 'Winter break'})
    kind = SelectField('Type', choices=[], validators=[DataRequired()])
    start_date = DateField('First day', validators=[DataRequired()])
    end_date = DateField('Last day', validators=[DataRequired()])
    site_id = SelectField('Site', coerce=int, choices=[], validators=[Optional()])
    submit = SubmitField('Add dates')

    def validate_end_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError('The last day cannot be before the first day.')


class CsvImportUploadForm(FlaskForm):
    csv_file = FileField('CSV file', validators=[FileRequired(), FileAllowed(['csv'], 'CSV files only.')])
    submit = SubmitField('Validate & import')