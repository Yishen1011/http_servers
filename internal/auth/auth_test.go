package auth

import (
	"testing"

	"net/http"
	"time"

	"github.com/google/uuid"
)

func TestCheckHashPasswords(t *testing.T) {
	password1 := "this_is_my_password123!"
	password2 := "this_is_not_my_password456!"
	hash1, _ := HashPassword(password1)
	hash2, _ := HashPassword(password2)

    tests := []struct {
		name     string;
		password string;
		hashed   string;
		expected bool;
		wantErr  bool;
	}{
		{
			name:     "Correct password",
			password: password1,
			hashed:   hash1,
			expected: true,
			wantErr:  false,
		},
		{
			name:      "Wrong password",
			password:  "wrong_password",
			hashed:    hash1,
			expected:  false,
			wantErr:   false,
		},
		{
			name:     "Case sensitive password",
			password: "This_is_my_password123!",
			hashed:   hash1,
			expected: false,
			wantErr:  false,
		},
		{
			name:     "Password doesn't match different hash",
			password: password1,
			hashed:   hash2,
			expected: false,
			wantErr:  false,
		},
		{
			name:     "Empty password",
			password: "",
			hashed:   hash1,
			expected: false,
			wantErr:  false,
		},
		{
			name:     "Invalid hash",
			password: password1,
			hashed:   "invalidhash",
			expected: false,
			wantErr:  true,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			match, err := CheckPasswordHash(tt.password, tt.hashed)
			if (err != nil) != tt.wantErr {
				t.Errorf("CheckPasswordHash() error = %v, wantErr %v", err, tt.wantErr)
			}
			if !tt.wantErr && match != tt.expected {
				t.Errorf("CheckPasswordHash() expects %v, got %v", tt.expected, match)
			}
		})
	}
}

func TestValidateJWT(t *testing.T) {
	userID1 := uuid.New()
	secret1 := "some-secret-string"

	userID2 := uuid.New()
	secret2 := "other-secret-string"

	expireAnHour := time.Hour

	userID3 := uuid.New()
	secret3 := "expired-secret-string"
	expired := -time.Second

	token1, _ := MakeJWT(userID1, secret1, expireAnHour)
	token2, _ := MakeJWT(userID2, secret2, expireAnHour)
	expiredToken, _ := MakeJWT(userID3, secret3, expired)

    tests := []struct {
		name        string;
		userID      uuid.UUID;
		tokenSecret string;
		tokenString string;
		expected    bool;
		wantErr     bool;
	}{
		{
			name:        "Correct Token",
			userID:      userID1,
			tokenSecret: secret1,
			tokenString: token1,
			expected:    true,
			wantErr:     false,
		},
		{
			name:        "Wrong Token",
			userID:      userID1,
			tokenSecret: secret1,
			tokenString: token2,
			expected:    false,
			wantErr:     true,
		},
		{
			name:        "Wrong Secret",
			userID:      userID1,
			tokenSecret: secret2,
			tokenString: token1,
			expected:    false,
			wantErr:     true,
		},
		{
			name:        "Expired Token",
			userID:      userID3,
			tokenSecret: secret3,
			tokenString: expiredToken,
			expected:    false,
			wantErr:     true,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {

			userID, err := ValidateJWT(tt.tokenString, tt.tokenSecret)
			if (err != nil) != tt.wantErr {
				t.Errorf("ValidateJWT() error = %v, wantErr %v", err, tt.wantErr)
			}
			if !tt.wantErr && userID != tt.userID {
				t.Errorf("ValidateJWT() expects %v, got %v", tt.userID, userID)
			}
		})
	}
}

func TestGetBearerToken(t *testing.T) {
	headers1 := http.Header{}
	headers1.Set("Authorization", "Bearer abc123")

	headers2 := http.Header{}
	headers2.Set("Authorization", "Basic abc123")

	headers3 := http.Header{}

	headers4 := http.Header{}
	headers4.Set("Authorization", "Bearer ")

    tests := []struct {
    name        string
    headers     http.Header
    wantToken   string
    wantErr     bool
	}{
		{
			name:      "Correct Token",
			headers:   headers1,
			wantToken: "abc123",
			wantErr:   false,
		},
		{
			name:      "No Bearer prefix",
			headers:   headers2,
			wantToken: "abc123",
			wantErr:   true,
		},
		{
			name:      "No Authorization Header",
			headers:   headers3,
			wantToken: "",
			wantErr:   true,
		},
		{
			name:      "No token after Bearer prefix",
			headers:   headers4,
			wantToken: "",
			wantErr:   true,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			token, err := GetBearerToken(tt.headers)
			if (err != nil) != tt.wantErr {
				t.Errorf("GetBearerToken() error = %v, wantErr %v", err, tt.wantErr)
			}
			if !tt.wantErr && token != tt.wantToken {
				t.Errorf("GetBearerToken() expects %v, got %v", tt.wantToken, token)
			}
		})
	}
}
