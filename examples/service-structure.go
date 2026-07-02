package main

type Service struct {
	db     *Database
	cache  *Cache
	logger Logger
}

// DO: Constructor injection
func NewService(db *Database, cache *Cache, logger Logger) *Service {
	return &Service{
		db:     db,
		cache:  cache,
		logger: logger,
	}
}

// DO: Clear responsibility
func (s *Service) GetUser(ctx context.Context, userID string) (*User, error) {
	// Try cache first
	user, err := s.cache.Get(ctx, userID)
	if err == nil {
		return user, nil
	}

	// Fall back to database
	user, err = s.db.GetUser(ctx, userID)
	if err != nil {
		s.logger.Error("failed to get user", err)
		return nil, err
	}

	// Update cache
	_ = s.cache.Set(ctx, userID, user, 1*time.Hour)
	return user, nil
}
