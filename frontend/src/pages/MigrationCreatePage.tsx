import React from "react";
import { MigrationWizard } from "../components/migration/MigrationWizard";

export const MigrationCreatePage: React.FC<{ isResuming?: boolean }> = ({ isResuming = false }) => {
  return <MigrationWizard isResuming={isResuming} />;
};