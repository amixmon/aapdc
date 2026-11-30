import { Box } from '@mui/material';

interface OrganizationLogoProps {
  size?: number;
}

export function OrganizationLogo({ size = 48 }: OrganizationLogoProps) {
  return (
    <Box
      component="img"
      src={`${import.meta.env.BASE_URL}addis-plan-bureau.webp`}
      alt="Addis Ababa City Administration Plan and Development Bureau"
      draggable={false}
      sx={{
        display: 'block',
        width: size,
        height: size,
        flexShrink: 0,
        objectFit: 'contain',
      }}
    />
  );
}
