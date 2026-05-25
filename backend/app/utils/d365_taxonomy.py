"""
D365 F&O Complete Module Taxonomy
==================================
Comprehensive mapping: Module → Submodule → canonical D365 tables.
Used for auto-classification, UI browser, and schema review mapping.
"""

from typing import Optional, Tuple

D365_TAXONOMY: dict[str, dict[str, dict]] = {

    # ════════════════════════════════════════════════════════════
    # FINANCE
    # ════════════════════════════════════════════════════════════
    "Finance": {
        "General Ledger": {
            "tables": [
                "Ledger", "LedgerParameters", "LedgerJournalTable", "LedgerJournalTrans",
                "MainAccount", "MainAccountCategory", "LedgerChartOfAccounts",
                "DimensionAttributeValueCombination", "DimensionAttributeValueSet",
                "DimensionAttribute", "DimensionAttributeValue", "DimensionHierarchy",
                "FiscalCalendar", "FiscalCalendarPeriod", "FiscalYear",
                "GeneralJournalEntry", "GeneralJournalAccountEntry",
                "ExchangeRate", "ExchangeRateCurrencyPair", "ExchangeRateType",
                "Currency", "CurrencyConfig",
                "LedgerAllocationRule", "LedgerAllocationBasis",
                "LedgerAllocationRuleSource", "LedgerAllocationRuleDestination",
                "BudgetModel", "BudgetTransactionLine", "BudgetTransactionHeader",
                "BudgetRevisionLine", "BudgetAllocationTerm",
                "BudgetControlConfiguration", "BudgetControlGroup",
                "BudgetParameters", "BudgetPlanningConfiguration",
                "LedgerClosingTable", "LedgerClosingTrans",
                "LedgerPeriodCode", "LedgerFiscalClosePerCompany",
                "LedgerBalanceCache", "LedgerBalanceCacheDimTrans",
                "LedgerInquiryPerCompany", "LedgerInquiryPerCompanyDimTrans",
            ],
            "keywords": ["gl_", "ledger", "journal", "chart_of_acc", "coa",
                         "fiscal", "exchange_rate", "currency", "main_account",
                         "budget", "dimension", "allocat"],
        },
        "Accounts Payable": {
            "tables": [
                "VendTable", "VendGroup", "VendAccountInfo",
                "VendInvoiceJour", "VendInvoiceTrans", "VendInvoiceMatchingLine",
                "VendTrans", "VendTransOpen", "VendSettlement",
                "VendPaymJour", "VendPaymTrans", "VendPaymProposalJour",
                "PurchTable", "PurchLine", "PurchParmTable", "PurchParmLine",
                "VendInvoiceInfoTable", "VendInvoiceInfoLine",
                "VendBankAccount", "VendLedgerAccounts", "VendDefaultAccounts",
                "VendParameters", "PaymTerm", "PaymDay", "PaymDayLine",
                "PaymMode", "PaymSpec", "CashDisc",
                "VendOpenTrans", "VendInvoiceRegister",
                "PurchPurchaseOrder", "PurchAutoCreate_PurchTable",
                "VendRequestCategoryTable", "VendRequestCategoryGroup",
                "TaxGroup", "TaxGroupData", "TaxItemGroup",
            ],
            "keywords": ["ap_", "vendor", "vend_", "payable", "supplier",
                         "purchase_inv", "purch_inv", "payment_", "paym_"],
        },
        "Accounts Receivable": {
            "tables": [
                "CustTable", "CustGroup", "CustAccountInfo",
                "CustInvoiceJour", "CustInvoiceTrans",
                "CustTrans", "CustTransOpen", "CustSettlement",
                "CustPaymJour", "CustPaymTrans", "CustPaymProposalJour",
                "CustBankAccount", "CustLedgerAccounts", "CustDefaultAccounts",
                "CustParameters", "CustOpenTrans",
                "FreeTextInvoice", "FreeTextInvoiceLine",
                "CustCollectionLetterJour", "CustCollectionLetterTrans",
                "CustInterestJour", "CustInterestTrans",
                "CustWriteOff", "CustVendPaymProposal",
                "CustInvoiceTable", "CustInvoiceLine",
                "CustQuotation", "CustQuotationLine",
                "CustPackingSlip", "CustPackingSlipLine",
                "CustConfirmJour", "CustConfirmTrans",
            ],
            "keywords": ["ar_", "customer", "cust_", "receivable",
                         "sales_inv", "receipt", "free_text_inv", "collection"],
        },
        "Fixed Assets": {
            "tables": [
                "AssetTable", "AssetGroup", "AssetGroupId",
                "AssetBook", "AssetBookTable", "AssetBookMerge",
                "AssetTrans", "AssetDepreciationProfile", "AssetDepreciationProfileDetail",
                "AssetLease", "AssetLeaseBook", "AssetLeasePaymentSchedule",
                "AssetLeaseExecution", "AssetLeaseModification",
                "AssetDisposalParameters", "AssetParameters",
                "AssetAcquisition", "AssetDisposal", "AssetTransfer",
                "AssetComponent", "AssetSplit", "AssetMerge",
                "AssetInsurance", "AssetLocation", "AssetLending",
                "AssetWorkspace", "AssetStatus", "AssetChangeGroup",
                "AssetStandardReplacement", "AssetStandardReplacementGroup",
            ],
            "keywords": ["fa_", "fixed_asset", "asset_group", "depreciation",
                         "asset_book", "asset_trans", "asset_lease", "asset_acq"],
        },
        "Cash and Bank Management": {
            "tables": [
                "BankAccountTable", "BankAccountTrans", "BankGroup",
                "BankTransType", "BankChequeTable", "BankChequeTrans",
                "BankReconciliationHeader", "BankReconciliationLine",
                "BankParameters", "BankCoda", "BankCodaTrans",
                "CashParameters", "CashLedgerAccount",
                "LedgerJournalTable", "LedgerJournalTrans",
                "BankLG", "BankLGGuarantee", "BankLGDocument",
            ],
            "keywords": ["bank_", "cash_", "reconcili", "cheque", "coda"],
        },
        "Tax": {
            "tables": [
                "TaxTable", "TaxGroup", "TaxGroupData",
                "TaxItemGroup", "TaxItemGroupHeading",
                "TaxTrans", "TaxTransGeneralJournalAccountEntry",
                "TaxParameters", "TaxReportVoucher",
                "TaxWithhold", "TaxWithholdGroup", "TaxWithholdTrans",
                "TaxWithholdGeneralJournalAccountEntry",
                "TaxPeriod", "TaxRegistration",
                "TaxAuthority", "TaxLimit",
                "TaxValue", "TaxData", "TaxOnItem",
            ],
            "keywords": ["tax_", "_tax", "vat_", "gst_", "withhold"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # SUPPLY CHAIN MANAGEMENT
    # ════════════════════════════════════════════════════════════
    "Supply Chain Management": {
        "Inventory Management": {
            "tables": [
                "InventTable", "InventTableModule",
                "InventItemGroup", "InventItemGroupItem",
                "InventDim", "InventDimCombination", "InventDimGroup",
                "InventSite", "InventSiteId", "InventLocationId",
                "InventWarehouse", "WMSWarehouse", "WMSLocation",
                "WMSLocationId", "WMSPalletId",
                "InventTrans", "InventTransOrigin",
                "InventTransOrigin_PurchLine", "InventTransOrigin_SalesLine",
                "InventTransOrigin_InventJournal", "InventTransOrigin_Production",
                "InventTransOrigin_Transfer", "InventTransOrigin_Counting",
                "InventOnhand", "InventSum",
                "InventJournalTable", "InventJournalTrans",
                "InventJournalName", "InventJournalCheckPost",
                "InventItemLocation", "InventItemSalesSetup",
                "InventItemPurchSetup", "InventItemInventSetup",
                "InventParameters", "InventModelGroup",
                "InventTrackingDimGroup", "InventTrackingDimGroupItem",
                "InventStorageDimGroup", "InventStorageDimGroupItem",
                "InventSerialId", "InventBatchId", "InventBatch",
                "InventLotId", "InventColorId", "InventSizeId",
                "InventVersionId", "ConfigId", "ConfigGroup",
                "EcoResProduct", "EcoResProductMaster",
                "EcoResDistinctProduct", "EcoResProductCategory",
                "EcoResCategory", "EcoResCategoryHierarchy",
                "EcoResStorageDimensionGroup", "EcoResTrackingDimensionGroup",
                "EcoResProductDimensionGroup",
                "EcoResProductTranslation", "EcoResProductIdentifier",
                "EcoResProductVariant", "EcoResProductMasterDimensionAttribute",
                "EcoResConfiguration", "EcoResColor", "EcoResSize",
                "EcoResStyle", "EcoResProductUnitConversion",
                "InventCountingReasonCode", "InventCountingReasonCodePolicy",
                "InventItemOrderSetup", "InventItemSetupSupplyType",
                "InventTestTable", "InventTestGroup", "InventTestGroupMember",
                "InventQualityOrderTable", "InventQualityOrderLine",
                "InventNonConformanceTable", "InventQuarantineOrder",
                "InventCertificateOfAnalysis",
            ],
            "keywords": ["inv_", "invent_", "item_", "product_", "warehouse_",
                         "wms_", "stock_", "sku_", "location_", "batch_",
                         "serial_", "eco_res", "onhand", "counting"],
        },
        "Procurement and Sourcing": {
            "tables": [
                "PurchTable", "PurchLine", "PurchParmTable", "PurchParmLine",
                "PurchRFQTable", "PurchRFQLine", "PurchRFQCaseTable", "PurchRFQCaseLine",
                "PurchReqTable", "PurchReqLine", "PurchReqTableHistory",
                "PurchAgreementHeader", "PurchAgreementLine",
                "PurchParameters", "PurchOrderParameters",
                "VendCategory", "ProcCategoryTable", "ProcCategoryHierarchy",
                "PurchPriceDiscTable", "PurchPriceDiscAdmTable",
                "PurchAutoCreate_PurchTable", "PurchAutoCreate_PurchLine",
                "PurchPolicy", "PurchPolicyRule",
                "PurchReqApproval", "PurchReqConsolidation",
                "VendRequestCategoryTable", "VendRequestCategoryGroup",
                "VendRequestAppStatus", "VendCertificationType",
                "PurchLineDlvSchedule", "PurchTableHistory",
                "PurchCommitmentLine", "PurchCommitmentHeader",
            ],
            "keywords": ["proc_", "purch_", "po_", "req_", "rfq_",
                         "requisition", "purchase_order", "vendor_cat",
                         "agreement", "sourcing"],
        },
        "Sales and Marketing": {
            "tables": [
                "SalesTable", "SalesLine", "SalesParmTable", "SalesParmLine",
                "SalesQuotationTable", "SalesQuotationLine",
                "SalesQuotationParmTable", "SalesQuotationParmLine",
                "SalesAgreementHeader", "SalesAgreementLine",
                "SalesParameters", "SalesOrderParameters",
                "SalesPriceDiscTable", "PriceDiscTable", "PriceDiscAdmTable",
                "SalesDeliverySchedule", "SalesDeliveryNote",
                "InventItemSalesSetup", "SalesCommission",
                "SalesCommissionSalesGroup", "SalesCommissionCustGroup",
                "CustConfirmJour", "CustConfirmTrans",
                "CustPackingSlip", "CustPackingSlipTrans",
                "CustInvoiceJour", "CustInvoiceTrans",
                "SalesLineDlvSchedule", "SalesTableHistory",
                "MarkupTrans", "MarkupTable",
                "SalesCategory", "SalesPolicy", "SalesPolicyRule",
                "SMASalesUnitMember", "SMMBusRelSector",
            ],
            "keywords": ["sales_", "so_", "quotation_", "price_list_",
                         "sales_order", "charge_", "delivery_", "cust_invoice",
                         "packing_slip", "confirm_"],
        },
        "Warehouse Management": {
            "tables": [
                "WHSWarehouse", "WHSLocation", "WHSLocationProfile",
                "WHSLocationFormat", "WHSLocationFormatLine",
                "WHSInventStatus", "WHSInventStatusGroup",
                "WHSWorkTable", "WHSWorkLine", "WHSWorkTemplate",
                "WHSShipmentTable", "WHSLoadTable", "WHSLoadLine",
                "WHSContainerTable", "WHSContainerLine", "WHSContainerGroup",
                "WHSRFMenuItemTable", "WHSDocumentRoutingTable",
                "WHSWave", "WHSWaveTable", "WHSWaveTemplate",
                "WHSParameters", "WHSClusterProfile",
                "WHSPackProfile", "WHSSortTemplate",
                "WHSLicensePlate", "WHSLicensePlateHistory",
                "WHSWarehouseGroup", "WHSZone", "WHSZoneGroup",
                "WHSConsolidateShipmentPolicy", "WHSShipmentConsolidationPolicy",
            ],
            "keywords": ["whs_", "wave_", "shipment_", "load_", "container_",
                         "license_plate", "warehouse_mgmt"],
        },
        "Transportation Management": {
            "tables": [
                "TMSRoute", "TMSRoutePlan", "TMSRouteSegment",
                "TMSShipment", "TMSCarrier", "TMSCarrierService",
                "TMSHubMaster", "TMSHubAccessorial",
                "TMSTransportationStatus", "TMSAppointment",
                "TMSParameters", "TMSRateBase", "TMSRateBaseDetail",
                "TMSAccessorialMaster", "TMSAccessorialAssignment",
                "TMSFreightBillType", "TMSCustomerTransitTime",
                "TMSTransitTimeEngine", "TMSMilestone",
            ],
            "keywords": ["tms_", "transport_", "route_", "carrier_", "shipment_",
                         "freight_"],
        },
        "Master Planning": {
            "tables": [
                "ReqPlanTable", "ReqPlanVersion", "ReqTransPo",
                "ReqTrans", "ReqItemTable", "ReqItemCoverage",
                "ReqParameters", "ReqGroup", "ReqPO",
                "ReqTransCov", "ReqIntercompanyDemand",
                "ReqCalcPurchFutures", "ReqCalcSalesFutures",
                "ReqDatePolicy", "ReqSafetyKey",
            ],
            "keywords": ["mrp_", "req_plan", "master_plan", "demand_plan",
                         "coverage", "forecast", "req_trans", "req_item"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # MANUFACTURING
    # ════════════════════════════════════════════════════════════
    "Manufacturing": {
        "Bill of Materials": {
            "tables": [
                "BOMTable", "BOMVersion", "BOM", "BOMCalcGroup",
                "BOMConsistOf", "BOMConfigRule", "BOMParameters",
                "BOMRouteVersionGroup", "BOMItemGroup",
                "BOMCalcTable", "BOMCalcTrans",
            ],
            "keywords": ["bom_", "bill_of_mat"],
        },
        "Production Control": {
            "tables": [
                "ProdTable", "ProdLine", "ProdBOM", "ProdRoute",
                "ProdRouteTrans", "ProdJournalTable", "ProdJournalTrans",
                "ProdParameters", "ProdPool", "ProdStatus",
                "ProdGroup", "ProdCategory", "ProdCostStatement",
                "ProdPickingList", "ProdPickingListLine",
                "ProdPickingListJournal", "ProdPickingListTrans",
                "ProdReportFinished", "ProdReportFinishedLine",
            ],
            "keywords": ["prod_", "production_", "work_order_",
                         "shop_floor_", "mfg_"],
        },
        "Routes and Operations": {
            "tables": [
                "RouteTable", "RouteVersion", "RouteOpr", "RouteGroup",
                "WrkCtrTable", "WrkCtrGroup", "WrkCtrCapRes",
                "RouteOprTable", "RouteParameters",
                "WrkCtrResourceGroup", "WrkCtrCapability",
                "WrkCtrScheduleInterval", "WrkCtrCalendarTable",
            ],
            "keywords": ["route_", "operation_", "wrk_ctr_", "work_ctr_",
                         "workcenter_", "capacity_"],
        },
        "Quality Management": {
            "tables": [
                "InventQualityOrderTable", "InventQualityOrderLine",
                "InventTestTable", "InventTestGroup", "InventTestGroupMember",
                "InventTestVariable", "InventTestVariableOutcome",
                "InventNonConformanceTable", "InventNonConformanceTrans",
                "InventQuarantineOrder", "InventCertificateOfAnalysis",
                "InventTestInstrument", "InventTestAssociation",
            ],
            "keywords": ["quality_", "qc_", "qa_", "nonconform_",
                         "quarantine_", "insp_", "cert_", "test_"],
        },
        "Lean Manufacturing": {
            "tables": [
                "LeanProductionFlow", "LeanProductionFlowActivity",
                "LeanProductionFlowVersion", "LeanScheduleGroup",
                "LeanKanban", "LeanKanbanJob",
                "LeanRule", "LeanReplacementGroup",
            ],
            "keywords": ["lean_", "kanban_", "production_flow"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # HUMAN RESOURCES
    # ════════════════════════════════════════════════════════════
    "Human Resources": {
        "Workers and Positions": {
            "tables": [
                "HcmWorker", "HcmWorkerType", "HcmWorkerActionHire",
                "HcmEmployment", "HcmEmploymentType", "HcmEmploymentAction",
                "HcmPosition", "HcmPositionType", "HcmPositionDuration",
                "HcmPositionHierarchy", "HcmPositionWorkerAssignment",
                "HcmDepartment", "HcmJobDetail", "HcmJob", "HcmJobFunction",
                "HcmPersonnelNumberSeq", "HcmParameters",
                "DirPerson", "DirOrganization", "DirPartyTable",
                "DirPersonName", "DirOrganizationName",
            ],
            "keywords": ["hr_", "worker_", "employee_", "hcm_", "position_",
                         "dept_", "department_", "empl_", "hire"],
        },
        "Payroll": {
            "tables": [
                "PayrollEarningCode", "PayrollEarningCodeGroup",
                "PayrollPayStatement", "PayrollPayStatementLine",
                "PayrollDeduction", "PayrollBenefitPlan",
                "PayrollWorkerEnrolledBenefit",
                "PayrollTaxCode", "PayrollTaxRegion",
                "PayrollParameters", "PayrollPayCycle", "PayrollPeriod",
                "PayrollAccountDistribution", "PayrollPremiumEarningPolicy",
                "PayrollWorkerPositionEarning", "PayrollEarningStatement",
            ],
            "keywords": ["payroll_", "pay_", "earning_", "deduction_",
                         "benefit_", "salary_", "wage_"],
        },
        "Leave and Absence": {
            "tables": [
                "LeaveType", "LeaveEnrollment", "LeaveRequest",
                "LeaveRequestDetail", "LeavePlan", "LeaveBalance",
                "LeaveParameters", "LeaveColor", "LeaveDateOverlapping",
            ],
            "keywords": ["leave_", "absence_", "holiday_", "pto_", "vacation_",
                         "timeoff"],
        },
        "Compensation": {
            "tables": [
                "HcmCompensationPlan", "HcmCompensationGrid",
                "HcmCompFixedPlanTable", "HcmCompVariablePlanTable",
                "HcmCompFixedEmpl", "HcmCompVariableAward",
                "HcmBenefitType", "HcmBenefit", "HcmBenefitPlan",
                "HcmWorkerBenefit",
            ],
            "keywords": ["comp_", "compensation_", "bonus_", "award_",
                         "benefit_plan"],
        },
        "Skills and Certifications": {
            "tables": [
                "HcmSkillType", "HcmSkill", "HcmWorkerSkill",
                "HcmEducationDegree", "HcmWorkerEducation",
                "HcmCertificateType", "HcmWorkerCertificate",
                "HcmCourse", "HcmCourseAttendeeLine",
                "HcmTestType", "HcmWorkerTest",
            ],
            "keywords": ["skill_", "cert_", "training_", "course_",
                         "education_", "qualification_"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # PROJECT MANAGEMENT AND ACCOUNTING
    # ════════════════════════════════════════════════════════════
    "Project Management and Accounting": {
        "Projects": {
            "tables": [
                "ProjTable", "ProjGroup", "ProjType", "ProjCategory",
                "ProjCategoryGroup", "ProjParameters",
                "ProjContract", "ProjInvoiceTable", "ProjInvoiceLine",
                "ProjFundingSource", "ProjFundingRule",
                "ProjBudgetCost", "ProjBudgetRevenue",
                "ProjForecastCost", "ProjForecastRevenue",
                "ProjValCheckCostTrans", "ProjValCheckEmplTrans",
                "ProjAdjustment", "ProjPostCostValue",
            ],
            "keywords": ["proj_", "project_", "pma_"],
        },
        "Timesheets": {
            "tables": [
                "TSTimesheetTable", "TSTimesheetLine",
                "TSTimesheetTrans", "TSTimesheetPeriod",
                "TSParameters", "TSTimeEntry", "TSTimeEntryDate",
                "TSLinePost", "TSTimesheetSignOff",
            ],
            "keywords": ["timesheet_", "ts_", "time_entry_"],
        },
        "Expense Reports": {
            "tables": [
                "TrvExpTable", "TrvExpTrans", "TrvExpNumberSequence",
                "TrvCostType", "TrvExpPolicy", "TrvParameters",
                "TrvRequisition", "TrvPayMethod", "TrvCreditCardImport",
            ],
            "keywords": ["expense_", "trv_", "travel_"],
        },
        "Resource Management": {
            "tables": [
                "BookableResource", "BookableResourceBooking",
                "BookableResourceCategory", "BookableResourceCharacteristic",
                "ProjResEmpl", "ProjResourceAssignments",
                "ResourceSetup", "ResourceGroup",
            ],
            "keywords": ["resource_", "booking_", "capacity_alloc_"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # RETAIL AND COMMERCE
    # ════════════════════════════════════════════════════════════
    "Retail and Commerce": {
        "Point of Sale": {
            "tables": [
                "RetailTransactionTable", "RetailTransactionSalesLine",
                "RetailTransactionPaymentTrans", "RetailTransactionDiscountTrans",
                "RetailTerminalTable", "RetailStoreTable",
                "RetailTillLayout", "RetailParameters",
                "RetailPosPermissionGroup", "RetailStaffTable",
            ],
            "keywords": ["retail_", "pos_", "store_", "till_", "terminal_"],
        },
        "Product Catalog": {
            "tables": [
                "RetailAssortmentTable", "RetailAssortmentProducts",
                "EcoResProduct", "RetailProductCategory",
                "RetailChannelTable", "RetailChannelProductAttribute",
                "RetailCatalog", "RetailCatalogProduct",
            ],
            "keywords": ["catalog_", "assortment_", "channel_"],
        },
        "Loyalty": {
            "tables": [
                "RetailLoyaltyCard", "RetailLoyaltyProgram",
                "RetailLoyaltyRewardPoint", "RetailLoyaltyTier",
                "RetailLoyaltyScheme", "RetailLoyaltySchemeLine",
            ],
            "keywords": ["loyalty_", "reward_", "points_"],
        },
        "E-Commerce": {
            "tables": [
                "RetailOnlineChannel", "RetailEcommerceProduct",
                "RetailEcommerceCategory", "RetailEcommerceAttribute",
            ],
            "keywords": ["ecommerce_", "online_channel"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # ASSET MANAGEMENT
    # ════════════════════════════════════════════════════════════
    "Asset Management": {
        "Functional Locations": {
            "tables": [
                "EntAssetFunctionalLocation", "EntAssetFunctionalLocationType",
                "EntAssetFunctionalLocationLifecycleState",
                "EntAssetFunctionalLocationLifecycleModel",
                "EntAssetFunctionalLocationAttribute",
            ],
            "keywords": ["functional_loc_", "ent_asset_func_"],
        },
        "Assets": {
            "tables": [
                "EntAssetObject", "EntAssetObjectType",
                "EntAssetObjectLifecycleState", "EntAssetObjectLifecycleModel",
                "EntAssetMeasurement", "EntAssetMeasurementJournal",
                "EntAssetAttribute", "EntAssetObjectAttributeValue",
                "EntAssetProduct", "EntAssetManufacturer",
                "EntAssetVendor", "EntAssetModel",
            ],
            "keywords": ["ent_asset_obj_", "asset_obj_", "maint_asset_"],
        },
        "Work Orders": {
            "tables": [
                "EntAssetWorkOrder", "EntAssetWorkOrderLine",
                "EntAssetWorkOrderLifecycleState",
                "EntAssetWorkOrderLifecycleModel",
                "EntAssetMaintenancePlan", "EntAssetMaintenancePlanLine",
                "EntAssetScheduledExecution", "EntAssetWorkOrderFault",
                "EntAssetChecklist", "EntAssetChecklistLine",
            ],
            "keywords": ["work_order_", "maintenance_", "maint_plan_",
                         "ent_asset_wo_"],
        },
        "Preventive Maintenance": {
            "tables": [
                "EntAssetMaintenanceSchedule", "EntAssetMaintenanceRound",
                "EntAssetMaintenanceRoundLine",
                "EntAssetMaintenanceSequence",
            ],
            "keywords": ["preventive_", "maint_round_", "maint_seq_"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # GLOBAL ADDRESS BOOK
    # ════════════════════════════════════════════════════════════
    "Global Address Book": {
        "Parties and Addresses": {
            "tables": [
                "DirPartyTable", "DirPartyPostalAddressView",
                "DirPersonName", "DirOrganizationName",
                "LogisticsPostalAddress", "LogisticsElectronicAddress",
                "LogisticsLocation", "LogisticsLocationRole",
                "DirPartyContactInfoView", "DirPartyRelationship",
                "LogisticsAddressCountryRegion", "LogisticsAddressState",
                "LogisticsAddressCity", "LogisticsAddressZipCode",
                "LogisticsAddressDistrict", "LogisticsAddressFormatLines",
            ],
            "keywords": ["party_", "address_", "postal_", "dir_",
                         "logistics_loc", "contact_info"],
        },
    },

    # ════════════════════════════════════════════════════════════
    # SYSTEM ADMINISTRATION
    # ════════════════════════════════════════════════════════════
    "System Administration": {
        "Number Sequences": {
            "tables": [
                "NumberSequenceTable", "NumberSequenceReference",
                "NumberSequenceGroup", "NumberSequenceScope",
                "NumberSequenceDatatype", "NumberSequenceHistory",
            ],
            "keywords": ["num_seq_", "number_seq_"],
        },
        "Data Management": {
            "tables": [
                "DMFEntity", "DMFDefinitionGroup", "DMFEntityWriterContract",
                "DMFExecution", "DMFDataSource",
                "DMFStagingTable", "DMFTargetTable",
            ],
            "keywords": ["dmf_", "data_mgmt_", "data_entity"],
        },
        "Batch Processing": {
            "tables": [
                "BatchJob", "BatchJobHistory", "Batch",
                "BatchConstraints", "BatchGroup",
            ],
            "keywords": ["batch_", "batchjob_"],
        },
    },
}


def _build_keyword_index():
    entries = []
    for module, subs in D365_TAXONOMY.items():
        for submodule, data in subs.items():
            for kw in data.get("keywords", []):
                entries.append((kw.lower(), module, submodule))
    entries.sort(key=lambda x: -len(x[0]))
    return entries

_KW_INDEX = _build_keyword_index()


def classify_module(table_name: str) -> Tuple[Optional[str], Optional[str]]:
    name_lower = table_name.lower()
    for kw, module, submodule in _KW_INDEX:
        if kw in name_lower:
            return module, submodule
    return None, None


def get_taxonomy_for_frontend() -> list[dict]:
    result = []
    for module, subs in D365_TAXONOMY.items():
        submodule_list = []
        for sub_name, data in subs.items():
            submodule_list.append({
                "name": sub_name,
                "tables": data.get("tables", []),
            })
        result.append({"name": module, "submodules": submodule_list})
    return result


def get_submodules_for_module(module_name: str) -> list[str]:
    subs = D365_TAXONOMY.get(module_name, {})
    return list(subs.keys())


def get_tables_for_submodule(module_name: str, submodule_name: str) -> list[str]:
    subs = D365_TAXONOMY.get(module_name, {})
    sub_data = subs.get(submodule_name, {})
    return sub_data.get("tables", [])


def get_all_d365_tables() -> list[str]:
    tables = []
    for subs in D365_TAXONOMY.values():
        for data in subs.values():
            tables.extend(data.get("tables", []))
    return sorted(set(tables))