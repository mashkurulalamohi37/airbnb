-- One database per service. Services never read each other's databases.
CREATE DATABASE identity;
CREATE DATABASE catalog;
CREATE DATABASE booking;
CREATE DATABASE payments;
CREATE DATABASE comms;
