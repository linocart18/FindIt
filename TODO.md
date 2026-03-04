# TODO: Integrate Features into Lost and Found Program

## Database Schema Update
- [ ] Add reporter_type column to items table in Findit.session.sql

## Backend Updates
- [x] Update Item class in backend.py to include reporter_type property and methods
- [x] Update submit_item route to handle reporter_type
- [x] Update update_item route to handle reporter_type

## Frontend Updates
- [ ] Update report.html: add reporter_type dropdown, change category to predefined dropdown
- [ ] Update edit_item.html: change category to dropdown, remove photo replacement functionality

## Testing
- [ ] Test form submissions and database updates
- [ ] Ensure dropdown options are consistent across forms
