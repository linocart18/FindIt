CREATE TABLE items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(50),
    status ENUM('Lost','Found') DEFAULT 'Pending',
    date_reported DATE,
    description TEXT,
    reported_by VARCHAR(100),
    reporter_type ENUM('Student','Teacher','Other') DEFAULT 'Other',
    photo_path VARCHAR(255),
    location VARCHAR(100),
    officer_name VARCHAR(100),
    organization VARCHAR(100),
    organization_email VARCHAR(100),
    organization_office_address VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE claims (
    claim_id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(150) NOT NULL,
    category VARCHAR(50),
    description TEXT,
    reported_by VARCHAR(100),
    date_reported DATETIME,
    officer_name VARCHAR(100),
    notes TEXT,
    claimant_name VARCHAR(100),
    student_id VARCHAR(20),
    status ENUM('Pending','Claimed','Rejected') DEFAULT 'Pending',
    claim_completed DATETIME
);

CREATE TABLE claim_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    claim_id INT NOT NULL,
    action VARCHAR(255),
    performed_by VARCHAR(100),
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (claim_id) REFERENCES claims(claim_id)
);                     

