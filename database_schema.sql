-- 评论点赞表
CREATE TABLE IF NOT EXISTS `comment_likes` (
  `user_id` INT NOT NULL,
  `comment_id` INT NOT NULL,
  `timestamp` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`, `comment_id`),
  FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  FOREIGN KEY (`comment_id`) REFERENCES `comments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 评论收藏表
CREATE TABLE IF NOT EXISTS `comment_favorites` (
  `user_id` INT NOT NULL,
  `comment_id` INT NOT NULL,
  `timestamp` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`, `comment_id`),
  FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  FOREIGN KEY (`comment_id`) REFERENCES `comments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 创建索引以优化查询性能
CREATE INDEX IF NOT EXISTS `idx_comment_likes_user_id` ON `comment_likes` (`user_id`);
CREATE INDEX IF NOT EXISTS `idx_comment_likes_comment_id` ON `comment_likes` (`comment_id`);
CREATE INDEX IF NOT EXISTS `idx_comment_likes_timestamp` ON `comment_likes` (`timestamp`);

CREATE INDEX IF NOT EXISTS `idx_comment_favorites_user_id` ON `comment_favorites` (`user_id`);
CREATE INDEX IF NOT EXISTS `idx_comment_favorites_comment_id` ON `comment_favorites` (`comment_id`);
CREATE INDEX IF NOT EXISTS `idx_comment_favorites_timestamp` ON `comment_favorites` (`timestamp`);
