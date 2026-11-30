// Fictional payments service used as a test fixture. Not production code.
package main

import (
	"encoding/json"
	"net/http"

	"gorm.io/gorm"
)

type Account struct {
	ID      string
	Balance float64
}

type transferRequest struct {
	From   string  `json:"from"`
	To     string  `json:"to"`
	Amount float64 `json:"amount"`
}

// transferFunds moves money between two accounts.
func transferFunds(db *gorm.DB, w http.ResponseWriter, r *http.Request) {
	var req transferRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, "bad request", http.StatusBadRequest)
		return
	}

	var from Account
	db.First(&from, "id = ?", req.From)
	from.Balance -= req.Amount
	db.Save(&from)

	var to Account
	db.First(&to, "id = ?", req.To)
	to.Balance += req.Amount
	db.Save(&to)

	w.WriteHeader(http.StatusOK)
}

// handleStripeWebhook credits an account when a payment succeeds.
func handleStripeWebhook(db *gorm.DB, w http.ResponseWriter, r *http.Request) {
	var event map[string]interface{}
	json.NewDecoder(r.Body).Decode(&event)

	data := event["data"].(map[string]interface{})
	object := data["object"].(map[string]interface{})
	accountID := object["metadata"].(map[string]interface{})["account_id"].(string)
	amount := object["amount"].(float64) / 100

	var account Account
	db.First(&account, "id = ?", accountID)
	account.Balance += amount
	db.Save(&account)

	w.WriteHeader(http.StatusOK)
}

func main() {
	http.ListenAndServe(":8080", nil)
}
