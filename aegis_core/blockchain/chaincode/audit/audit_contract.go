package main

import (
	"encoding/json"
	"fmt"
	"github.com/hyperledger/fabric-contract-api-go/contractapi"
	"time"
)

// AuditContract defines the Smart Contract structure
type AuditContract struct {
	contractapi.Contract
}

// AuditLog describes the immutable record
type AuditLog struct {
	TxID          string `json:"tx_id"`
	InputHash     string `json:"input_hash"`
	OutputHash    string `json:"output_hash"`
	ModelVersion  string `json:"model_version"`
	Timestamp     string `json:"timestamp"`
	RiskLevel     string `json:"risk_level"`
}

// CreateAudit adds a new record to the ledger
func (s *AuditContract) CreateAudit(ctx contractapi.TransactionContextInterface, txID string, inputHash string, outputHash string, modelVer string, risk string) error {
	// Check if exists
	exists, err := s.AuditExists(ctx, txID)
	if err != nil {
		return err
	}
	if exists {
		return fmt.Errorf("the audit %s already exists", txID)
	}

	audit := AuditLog{
		TxID:         txID,
		InputHash:    inputHash,
		OutputHash:   outputHash,
		ModelVersion: modelVer,
		RiskLevel:    risk,
		Timestamp:    time.Now().UTC().Format(time.RFC3339),
	}

	auditJSON, err := json.Marshal(audit)
	if err != nil {
		return err
	}

	// PutState writes to the ledger
	return ctx.GetStub().PutState(txID, auditJSON)
}

// AuditExists returns true when asset with given ID exists in world state
func (s *AuditContract) AuditExists(ctx contractapi.TransactionContextInterface, id string) (bool, error) {
	auditJSON, err := ctx.GetStub().GetState(id)
	if err != nil {
		return false, fmt.Errorf("failed to read from world state: %v", err)
	}
	return auditJSON != nil, nil
}

func main() {
	chaincode, err := contractapi.NewChaincode(new(AuditContract))
	if err != nil {
		fmt.Printf("Error creating audit chaincode: %s", err.Error())
		return
	}

	if err := chaincode.Start(); err != nil {
		fmt.Printf("Error starting audit chaincode: %s", err.Error())
	}
}