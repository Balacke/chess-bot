SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- =========================================================================
-- SCHEMA BUILD SECTION 
-- =========================================================================

DROP SCHEMA IF EXISTS `chess_engine_db`;
CREATE SCHEMA IF NOT EXISTS `chess_engine_db` DEFAULT CHARACTER SET utf8mb4;
USE `chess_engine_db`;


-- 1. Master Piece Type Lookup Table
CREATE TABLE IF NOT EXISTS `piece_type` (
  `idpiece_type` TINYINT UNSIGNED NOT NULL,
  `piece_color` TINYINT(2) UNSIGNED NOT NULL,
  `piece_name` VARCHAR(15) NOT NULL,
  PRIMARY KEY (`idpiece_type`),
  INDEX (`piece_color`))
ENGINE = InnoDB;

-- 2. Engine Versions 
CREATE TABLE IF NOT EXISTS `engine_version` (
  `idengine_version` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `version_name` VARCHAR(45) NOT NULL,
  PRIMARY KEY (`idengine_version`))
ENGINE = InnoDB;

-- 3. Engine Hyperparameters 
CREATE TABLE IF NOT EXISTS `engine_config` (
  `idengine_config` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `search_depth` TINYINT UNSIGNED NULL,
  `use_pruning` BOOLEAN NULL,
  PRIMARY KEY (`idengine_config`))
ENGINE = InnoDB;

-- 4. Piece Values 
CREATE TABLE IF NOT EXISTS `piece_value` (
  `idpiece_value` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `idengine_config` INT UNSIGNED NOT NULL,
  `idpiece_type` TINYINT UNSIGNED NOT NULL, 
  `piece_color` TINYINT(2) UNSIGNED NOT NULL,
  `value` INT NOT NULL,
  PRIMARY KEY (`idpiece_value`),
  CONSTRAINT `fk_val_config` FOREIGN KEY (`idengine_config`) REFERENCES `engine_config` (`idengine_config`),
  CONSTRAINT `fk_val_piece` FOREIGN KEY (`idpiece_type`) REFERENCES `piece_type` (`idpiece_type`),
  CONSTRAINT `fk_val_piece_color` FOREIGN KEY (`piece_color`) REFERENCES `piece_type` (`piece_color`))
ENGINE = InnoDB;

-- 5. Game Sessions
CREATE TABLE IF NOT EXISTS `game_session` (
  `idgame_session` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `idengine_version` INT UNSIGNED NOT NULL,
  `idengine_config` INT UNSIGNED NOT NULL,
  `played_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`idgame_session`),
  CONSTRAINT `fk_gs_version` FOREIGN KEY (`idengine_version`) REFERENCES `engine_version` (`idengine_version`),
  CONSTRAINT `fk_gs_config` FOREIGN KEY (`idengine_config`) REFERENCES `engine_config` (`idengine_config`))
ENGINE = InnoDB;

-- 6. Opening Line Parent Profile
CREATE TABLE IF NOT EXISTS `opening_line` (
  `idopening_line` INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `opening_name` VARCHAR(100) NOT NULL,
  `opening_hash` VARCHAR(64) NOT NULL,
  UNIQUE INDEX `hash_unique` (`opening_hash` ASC))
ENGINE = InnoDB;

-- 7. Opening Move Sequence (Child of Opening Line)
CREATE TABLE IF NOT EXISTS `opening_move` (
  `idopening_move` INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `idopening_line` INT UNSIGNED NOT NULL,
  `move_sequence_number` INT UNSIGNED NOT NULL, 
  `move_notation` VARCHAR(10) NOT NULL,         
  `weight` INT NOT NULL DEFAULT 100,            
  CONSTRAINT `fk_om_line` FOREIGN KEY (`idopening_line`) REFERENCES `opening_line` (`idopening_line`) ON DELETE CASCADE)
ENGINE = InnoDB;

-- 8. Position Evaluations
CREATE TABLE IF NOT EXISTS `position_evaluation` (
  `idposition_evaluation` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `idgame_session` INT UNSIGNED NOT NULL,
  `idopening_line` INT UNSIGNED NULL, 
  `evaluation` INT NOT NULL,          
  PRIMARY KEY (`idposition_evaluation`),
  CONSTRAINT `fk_pe_session` FOREIGN KEY (`idgame_session`) REFERENCES `game_session` (`idgame_session`),
  CONSTRAINT `fk_pe_line` FOREIGN KEY (`idopening_line`) REFERENCES `opening_line` (`idopening_line`))
ENGINE = InnoDB;

-- 9. Bitboards 
CREATE TABLE IF NOT EXISTS `bitboard` (
  `idbitboard` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `idposition_evaluation` INT UNSIGNED NOT NULL,
  `idpiece_type` TINYINT UNSIGNED NOT NULL, 
  `bitboard_value` BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY (`idbitboard`),
  CONSTRAINT `fk_bb_eval` FOREIGN KEY (`idposition_evaluation`) REFERENCES `position_evaluation` (`idposition_evaluation`),
  CONSTRAINT `fk_bb_piece` FOREIGN KEY (`idpiece_type`) REFERENCES `piece_type` (`idpiece_type`))
ENGINE = InnoDB;

-- 10. Hand Made Table: Move History Ledger
CREATE TABLE IF NOT EXISTS `piece_move` (
  `idpiece_move` INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `idgame_session` INT UNSIGNED NOT NULL,
  `idpiece_type` TINYINT UNSIGNED NOT NULL,
  `move_number` INT 
  UNSIGNED NOT NULL,
  `from_sq` TINYINT UNSIGNED NOT NULL,
  `to_sq` TINYINT UNSIGNED NOT NULL,
  `idcaptured_piece` TINYINT UNSIGNED NULL,
  CONSTRAINT `fk_pm_session` FOREIGN KEY (`idgame_session`) REFERENCES `game_session` (`idgame_session`),
  CONSTRAINT `fk_pm_piece` FOREIGN KEY (`idpiece_type`) REFERENCES `piece_type` (`idpiece_type`),
  CONSTRAINT `fk_pm_capture` FOREIGN KEY (`idcaptured_piece`) REFERENCES `piece_type` (`idpiece_type`)
);
	
-- 11. Hand Made Table: Movement Rules 
CREATE TABLE IF NOT EXISTS `piece_movement_rule` (
  `idpiece_movement_rule` INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  `idpiece_type` TINYINT UNSIGNED NOT NULL,
  `direction_offset` TINYINT NOT NULL,
  `max_steps` TINYINT NOT NULL,
  `move_type` VARCHAR(10) NOT NULL,
  CONSTRAINT `fk_pmr_piece` FOREIGN KEY (`idpiece_type`) REFERENCES `piece_type` (`idpiece_type`)
  );


-- =========================================================================
-- DATA Input
-- =========================================================================

-- 1. Engine Versions
INSERT INTO engine_version (version_name) 
VALUES
('Alpha1.0'), ('Alpha1.5'), ('Alpha2.0'), ('Alpha2.5'), ('Beta1.0'),
('Beta1.5'), ('Beta2.0'), ('Beta2.5'), ('Beta3.0'), ('Beta3.5');

-- 2. Engine Configurations
INSERT INTO engine_config (search_depth, use_pruning) 
VALUES
(1, 0), (2, 0), (3, 1), (3, 0), (4, 1), (4, 0), (5, 1), (5, 0), (6, 1), (7, 1), (8, 1), (9, 1), (10, 1);
    	
-- 3. Game Sessions
INSERT INTO game_session (idengine_version, idengine_config, played_at) 
VALUES
(1,1, DEFAULT), (1,2, DEFAULT), (1,3, DEFAULT), (2,1, DEFAULT), (2,2, DEFAULT), (2,3, DEFAULT), (2,4, DEFAULT), (2,5, DEFAULT), (3,2, DEFAULT), (3,3, DEFAULT), (4,4, DEFAULT), (4,5, DEFAULT), (4,4, '2025-11-20 18:45:00'), (1,4, '2024-08-05 11:00:00');
     
-- 4. Piece Types Lookup
INSERT INTO piece_type (idpiece_type,piece_color, piece_name) 
VALUES
(0,0, 'WHITE_PAWN'),   (1,0, 'WHITE_KNIGHT'), (2, 0,'WHITE_BISHOP'), 
(3,0, 'WHITE_ROOK'),   (4,0, 'WHITE_QUEEN'),  (5,0, 'WHITE_KING'),
(6,1, 'BLACK_PAWN'),   (7,1, 'BLACK_KNIGHT'), (8,1, 'BLACK_BISHOP'), 
(9,1, 'BLACK_ROOK'),   (10,1, 'BLACK_QUEEN'), (11,1, 'BLACK_KING');
    
-- 5. Piece Values 
INSERT INTO piece_value (idengine_config, idpiece_type,piece_color, value) 
VALUES
(3, 0,0, 1050), (3, 1,0, 2850), (3, 2,0, 3020), (3, 3,0, 5050),  (3, 4,0, 8970),  (3, 5,0, 999999),   (3, 0,1, -1050), (3, 1,1, -2850), (3, 2,1, -3020), (3, 3,1, -5050), (3, 4,1, -9030), (3, 5,1, -999999),
(5, 0,0, 1100), (5, 1,0, 2950), (5, 2,0, 3050), (5, 3,0, 4960),  (5, 4,0, 8750),  (5, 5,0, 9999999),  (5, 0,1, -1100), (5, 1,1, -2950), (5, 2,1, -3050), (5, 3,1, -4960), (5, 4,1, -8750), (5, 5,1, -9999999);

-- 6. Opening Lines Parent Profile
INSERT INTO opening_line (idopening_line, opening_name, opening_hash) 
VALUES
(1, 'Queens_Gambit', 'd2d4_d7d5_c2c4'),
(2, 'Sicilian_Defense:Alapin_Variation', 'e2e4_c7c5_c2c3'),
(3, 'Open_Game:Kings_Knight_Opening', 'e2e4_e7e5_g1f3'),
(4, 'French_Defense:Normal_Variation', 'e2e4_e7e6_d2d4'),
(5, 'Reti_Opening', 'g1f3_d7d5_c2c4'),
(6, 'Ruy_Lopez:Main_Line', 'e2e4_e7e5_g1f3_b8c6_b1f5_a7a6_b5a4_g8f6_O-O_f8e7'),
(7, 'Giuoco_Piano:Main_Line', 'e2e4_e7e5_g1f3_b8c6_f1c4_f8c5_c2c3_g8f6_d2d3_d7d6'),
(8, 'Four_Knights:Scotch_Variation', 'e2e4_e7e5_g1f3_b8c6_b1c3_g8f6_d2d4_e7d4_f3d4_f8b4'),
(9, 'Scotch_Game:Classical_Variation', 'e2e4_e7e5_g1f3_b8c6_d2d4_e5d4_f3d4_f8c5_c2c3_d8f6'),
(10, 'Petrov_Defense:Classical_Attack', 'e2e4_e7e5_g1f3_g8f6_f3e5_d7d6_e5f3_f6e4_d2d4_d6d5'),
(11, 'Sicilian_Defense:Najdorf_Variation', 'e2e4_c7c5_g1f3_d7d6_d2d4_c5d4_f3d4_g8f6_b1c3_a7a6'),
(12, 'Sicilian_Defense:Dragon_Variation', 'e2e4_c7c5_g1f3_d7d6_d2d4_c5d4_f3d4_g8f6_b1c3_g7g6'),
(13, 'Sicilian_Defense:Closed_Variation', 'e2e4_c7c5_b1c3_b8c6_g2g3_g7g6_f1g2_f8g7_d2d3_d7d6'),
(14, 'French_Defense:Winawer_Variation', 'e2e4_e7e6_d2d4_d7d5_b1c3_f8b4_e4e5_c7c5_a2a3_b4c3'),
(15, 'Caro-Kann_Defense:Advance_Variation', 'e2e4_c7c6_d2d4_d7d5_e4e5_c8f5_g1f3_e7e6_f1e2_c6c5'),
(16, 'Caro-Kann_Defense:Classical_Variation', 'e2e4_c7c6_d2d4_d7d5_b1c3_d5e4_c3e4_c8f5_e4g3_f5g6'),
(17, 'Scandinavian_Defense:Classical_Variation', 'e2e4_d7d5_e4d5_d8d5_b1c3_d5a5_d2d4_g8f6_g1f3_c8f5'),
(18, 'Pirc_Defense:Classical_System', 'e2e4_d7d6_d2d4_g8f6_b1c3_g7g6_g1f3_f8g7_f1e2_O-O'),
(19, 'Queens_Gambit_Declined:Orthodox', 'd2d4_d7d5_c2c4_e7e6_b1c3_g8f6_c1g5_f8e7_e2e3_O-O'),
(20, 'Slav_Defense:Quiet_System', 'd2d4_d7d5_c2c4_c7c6_g1f3_g8f6_e2e3_c8f5_b1c3_e7e6'),
(21, 'Nimzo-Indian_Defense:Classical_With_e3', 'd2d4_g8f6_c2c4_e7e6_b1c3_f8b4_e2e3_O-O_f1d3_d7d5'),
(22, 'Kings_Indian_Defense:Classical_Variation', 'd2d4_g8f6_c2c4_g7g6_b1c3_f8g7_e2e4_d7d6_g1f3_O-O'),
(23, 'Grünfeld_Defense:Exchange_Variation', 'd2d4_g8f6_c2c4_g7g6_b1c3_d7d5_c4d5_f6d5_e2e4_d5c3'),
(24, 'Catalan_Opening:Closed_Variation', 'd2d4_g8f6_c2c4_e7e6_g1f3_d7d5_g2g3_f8e7_f1g2_O-O'),
(25, 'English_Opening:Symmetrical_Variation', 'c2c4_c7c5_b1c3_b8c6_g1f3_g8f6_g2g3_g7g6_f1g2_f8g7');
-- 7. Opening Move Array Sequencer
INSERT INTO opening_move (idopening_line, move_sequence_number, move_notation, weight) 
VALUES
(1, 1, 'd2d4', 100), (1, 2, 'd7d5', 100), (1, 3, 'c2c4', 95), 
(2, 1, 'e2e4', 100), (2, 2, 'c7c5', 100), (2, 3, 'c2c3', 85),  
(3, 1, 'e2e4', 100), (3, 2, 'e7e5', 100), (3, 3, 'g1f3', 98),
(4, 1, 'e2e4', 100), (4, 2, 'e7e6', 98), (4, 3, 'd2d4', 96),
-- Reti Opening

-- Ruy Lopez (Line 6)
(6, 1, 'e2e4', 100), (6, 2, 'e7e5', 100), (6, 3, 'g1f3', 100), (6, 4, 'b8c6', 100), (6, 5, 'f1b5', 100),
(6, 6, 'a7a6', 98), (6, 7, 'b5a4', 95), (6, 8, 'g8f6', 92), (6, 9, 'O-O', 90), (6, 10, 'f8e7', 85),

-- Giuoco Piano (Line 7)
(7, 1, 'e2e4', 100), (7, 2, 'e7e5', 100), (7, 3, 'g1f3', 100), (7, 4, 'b8c6', 100), (7, 5, 'f1c4', 100),
(7, 6, 'f8c5', 96), (7, 7, 'c2c3', 94), (7, 8, 'g8f6', 91), (7, 9, 'd2d3', 88), (7, 10, 'd7d6', 85),

-- Four Knights (Line 8)
(8, 1, 'e2e4', 100), (8, 2, 'e7e5', 100), (8, 3, 'g1f3', 100), (8, 4, 'b8c6', 100), (8, 5, 'b1c3', 100),
(8, 6, 'g8f6', 99), (8, 7, 'd2d4', 95), (8, 8, 'e5xd4', 92), (8, 9, 'f3xd4', 90), (8, 10, 'f8b4', 88),

-- Scotch Game (Line 9)
(9, 1, 'e2e4', 100), (9, 2, 'e7e5', 100), (9, 3, 'g1f3', 100), (9, 4, 'b8c6', 100), (9, 5, 'd2d4', 100),
(9, 6, 'e5xd4', 99), (9, 7, 'f3xd4', 96), (9, 8, 'f8c5', 93), (9, 9, 'c2c3', 90), (9, 10, 'd8f6', 87),

-- Petrov Defense (Line 10)
(10, 1, 'e2e4', 100), (10, 2, 'e7e5', 100), (10, 3, 'g1f3', 100), (10, 4, 'g8f6', 100), (10, 5, 'f3xe5', 97),
(10, 6, 'd7d6', 95), (10, 7, 'e5f3', 92), (10, 8, 'f6xe4', 90), (10, 9, 'd2d4', 88), (10, 10, 'd6d5', 85);

-- 8. Position Evaluations
INSERT INTO position_evaluation (idgame_session, idopening_line, evaluation) 
VALUES
(1, NULL, 15), (2, 1, 35), (3, 2, -12), (4, 3, 0), (5, NULL, 540), (6, NULL, 3200), (7, NULL, -4500), (8, NULL, -2800);

INSERT INTO position_evaluation (idgame_session, idopening_line, evaluation) 
VALUES
(11, 18, -45),   -- Pirc Defense: Black is slightly better (-0.045 pawns)
(12, 19, 150),   -- Queen's Gambit Declined: White has a solid edge (+0.15 pawns)
(13, 20, 300),   -- Slav Defense: White is up a clear tactical advantage (+0.3 pawns)
(14, 21, -120),  -- Nimzo-Indian: Black has comfortable equality (-0.12 pawns)
(4,  22, 550),   -- King's Indian Defense: High sharpness position (+0.55 pawns)
(5,  23, -2100), -- Grünfeld Defense: Radical blunder found! (-2.1 pawns)
(6,  24, 20),    -- Catalan Opening: Balanced opening state (+0.02 pawns)
(7,  25, -15);   -- English Opening: Dead equal (-0.015 pawns)

-- 9. Bitboards (Hex Literal Expressions)
INSERT INTO bitboard (idposition_evaluation, idpiece_type, bitboard_value) 
VALUES
(1, 0, 0x000000000000FF00),  
(1, 6, 0x00FF000000000000), 
(1, 3, 0x0000000000000081), 
(2, 1, 0x0000000000000042), 
(3, 10, 0x0800000000000000); 

-- 10. Live Move Ledgers
INSERT INTO piece_move (idgame_session, move_number, idpiece_type, from_sq, to_sq, idcaptured_piece)
VALUES
(1, 1, 0, 12, 28, NULL), 
(1, 2, 0, 52, 36, NULL), 
(1, 3, 1,  6, 21, NULL), 
(1, 4, 2, 57, 42, NULL), 
(1, 5, 2,  5, 26, 0),
(1, 6, 0, 28, 36, NULL),
(1, 7, 0, 44, 36, 0),    -- Pawn captures Pawn
(1, 8, 1, 21, 36, 0),    -- Knight captures Pawn
(1, 9, 4, 59, 31, NULL),
(1, 10, 4, 3, 31, 4),   -- Queen captures Queen

-- Session 2 Moves (Medium length game)
(2, 1, 0, 11, 27, NULL),
(2, 2, 0, 51, 35, NULL),
(2, 3, 2, 2, 20, NULL),
(2, 4, 1, 62, 45, NULL),
(2, 5, 1, 6, 21, NULL),
(2, 6, 0, 35, 27, 0),    -- Pawn captures Pawn
(2, 7, 2, 20, 27, 0),    -- Bishop captures Pawn
(2, 8, 2, 61, 34, NULL),

-- Session 3 Moves (Longer game fragment)
(3, 1, 0, 12, 28, NULL),
(3, 2, 0, 52, 36, NULL),
(3, 3, 1, 1, 18, NULL),
(3, 4, 2, 57, 42, NULL),
(3, 5, 3, 0, 1, NULL),
(3, 6, 3, 56, 48, NULL),
(3, 7, 0, 28, 36, 0);    -- Pawn captures Pawn   

DESCRIBE piece_move;

-- 11. Piece Movement Rules
INSERT INTO piece_movement_rule (idpiece_type, direction_offset, max_steps, move_type)
VALUES
(3, 8, 7, 'SLIDING'),  
(3, 1, 7, 'SLIDING'),  
(2, 9, 7, 'SLIDING'),  
(0, 8, 1, 'STEPPING'), 
(1, 17, 1, 'JUMPING');


-- =========================================================================
-- SELECT QUERIES 
-- =========================================================================
USE `chess_engine_db`; -- Safely locks current environment to resolve Error 1146

-- Q1: View piece types sorted by database primary ID
SELECT idpiece_type, piece_name FROM piece_type ORDER BY idpiece_type ASC;

-- Q2: View active engine setups prioritizing deepest searches
SELECT idengine_config, search_depth, use_pruning FROM engine_config WHERE use_pruning = 1 ORDER BY search_depth DESC;

-- Q3: Show software versions chronologically
SELECT idengine_version, version_name FROM engine_version ORDER BY idengine_version DESC;

-- Q4: Check evaluation configuration metrics
SELECT idpiece_value, idengine_config, idpiece_type, value FROM piece_value ORDER BY value DESC;

-- Q5: Track logged game session run times
SELECT idgame_session, idengine_version, played_at FROM game_session ORDER BY played_at ASC;

-- Q6: Review active high-level structural opening system entries
SELECT idopening_line, opening_name, opening_hash FROM opening_line ORDER BY opening_name ASC;

-- Q7: Reconstruct chronological opening move variants dynamically
SELECT idopening_line, move_sequence_number, move_notation, weight FROM opening_move WHERE weight >= 90 ORDER BY idopening_line ASC, move_sequence_number ASC;

-- Q8: Identify tactical high-sharpness positional spikes
SELECT idposition_evaluation, idgame_session, evaluation FROM position_evaluation ORDER BY ABS(evaluation) DESC;

-- Q9: Check saved bitboard state snapshots
SELECT idbitboard, idpiece_type, bitboard_value FROM bitboard ORDER BY idpiece_type ASC;

-- Q10: Reconstruct an explicit chronological move log for game session 1
SELECT move_number, idpiece_type, from_sq, to_sq, idcaptured_piece FROM piece_move WHERE idgame_session = 1 ORDER BY move_number ASC;

-- Q11: Verify engine movement validation rules profiles
SELECT idpiece_type, move_type, max_steps FROM piece_movement_rule WHERE move_type = 'SLIDING' ORDER BY idpiece_type ASC;















-- ------------------------------------------------------------------------
-- New Queries
-- -------------------------------------------------------------------------
-- Find all opening moves after e4 and order it by score descending
SELECT *
FROM opening_line
WHERE opening_hash like '%e4%'
ORDER BY idopening_line DESC;

SELECT *
FROM opening_move
WHERE idopening_line IN (2,3,4, 6, 7, 8, 9,10,11,12,13,14,15,16,17,18,22,23)
ORDER BY weight DESC, move_sequence_number ASC, idopening_line DESC;

-- -----------------------------------------------------------------------
-- WEEK 6 Queries
-- ----------------------------------------------------------------------

-- Display pawn_evaluation
SELECT idposition_evaluation, evaluation, ROUND(evaluation/1000) AS pawn_evaluation
FROM position_evaluation
WHERE ROUND(evaluation/1000) <= -3 OR ROUND(evaluation/1000) >=3
ORDER BY pawn_evaluation DESC;

-- SESSION Recency check
SELECT idgame_session, idengine_version, HOUR(played_at) AS hour_played
FROM game_session
WHERE  YEAR(played_at) = YEAR(CURRENT_DATE())
ORDER BY played_at DESC
LIMIT 20;





-- WEEK 9 Focus on Left join
-- find the opening name and hash where the opening move table is null
SELECT opening_name, opening_hash, idopening_move
FROM opening_line
LEFT JOIN opening_move USING(idopening_line)
WHERE idopening_move IS NULL
ORDER BY opening_name ASC;



-- Find the configurations without any game sessions

SELECT idengine_config, search_depth, use_pruning, idgame_session
FROM engine_config
LEFT JOIN game_session USING (idengine_config)
WHERE idgame_session IS NULL
ORDER BY idengine_config ASC;


-- WEEK 10 GROUP BY / AGGREGATE FUNCTIONS

-- Moves per Session
SELECT idgame_session, COUNT(move_number) AS total_moves
FROM piece_move 
GROUP BY idgame_session
HAVING total_moves > 7
ORDER BY total_moves DESC;
USE chess_engine_db;

-- Capture frequency
SELECT piece_name, COUNT(idcaptured_piece) AS times_capt
FROM piece_move
RIGHT JOIN piece_type ON piece_move.idcaptured_piece = piece_type.idpiece_type
GROUP BY piece_name
ORDER BY times_capt DESC; 

-- Extra Left JOINS
-- 1 identify unsused engine configurations
SELECT idengine_config, search_depth, use_pruning, idgame_session, played_at
FROM engine_config
LEFT JOIN game_session USING(idengine_config)
ORDER BY idgame_session ASC;
-- Show all engine configurations and the game session and time when used.

-- 2 Track unused opening lines
SELECT opening_name, idgame_session, evaluation
FROM opening_line
LEFT JOIN position_evaluation USING(idopening_line)
ORDER BY evaluation DESC ,opening_name ASC;
-- Shows all opening names and if the game session and evaluation are being used.

-- 3 Tracks if an engine is used
SELECT version_name, COUNT(idgame_session) num_sessions
FROM engine_version
LEFT JOIN game_session USING (idengine_version)
GROUP BY version_name
ORDER BY num_sessions DESC;
-- Shows the number of times an engine version is used for a game session

-- 4 Shows the piece movement rules for each piece
SELECT piece_name, direction_offset, max_steps, move_type
FROM piece_type
LEFT JOIN piece_movement_rule USING(idpiece_type)
ORDER BY move_type DESC, piece_name ASC;


-- Week 11 CTE & View Queries

-- 1. Identify which engine version at which search depth made which evaluation
-- This is useful for debuging the engine to check which engine made a mistake
WITH engine_session_details AS (
	SELECT gs.idgame_session, ev. version_name, ec. search_depth, ec.use_pruning
    FROM game_session gs
    INNER JOIN engine_version ev USING(idengine_version)
    INNER JOIN engine_config ec USING (idengine_config)
)
SELECT esd.version_name, esd.search_depth, esd.use_pruning, pe.idposition_evaluation, pe.evaluation
FROM position_evaluation pe
INNER JOIN engine_session_details esd
WHERE ABS(pe.evaluation) >=300
ORDER BY ABS(pe.evaluation) DESC;
    
-- 2. Checks how often each opening position is reached and what the average evaluation for it is.
-- It is Useful becuase it makes easy to check what the average evaluation and how many times the engine evaluated each opening 

CREATE OR REPLACE VIEW view_opening_book_coverage AS
SELECT ol.idopening_line, ol.opening_name, COUNT(pe.idposition_evaluation) AS times_reached, AVG(pe.evaluation) AS average_evaluation
FROM opening_line ol
LEFT JOIN position_evaluation pe USING (idopening_line)
GROUP BY ol.idopening_line, ol.opening_name;

SELECT * FROM view_opening_book_coverage ORDER BY times_reached DESC;

-- Subquery 1. FIND above  average evaluation spikes
SELECT gs.idgame_session, pe.evaluation, ev.version_name
FROM game_session gs
INNER JOIN engine_version  ev USING(idengine_version)
INNER JOIN position_evaluation pe USING(idgame_session)
WHERE ABS(pe.evaluation) > (
	SELECT AVG(ABS(pe.evaluation))
    FROM position_evaluation pe );



-- SUBQUERY 2. identify opening_lines leading to blunders

SELECT idopening_line, opening_name, evaluation
FROM opening_line
LEFT JOIN position_evaluation USING(idopening_line)
WHERE idopening_line IN (
	SELECT idopening_line
    FROM position_evaluation pe
    WHERE evaluation < 0);




SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;