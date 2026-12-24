SELECT left_host,right_host,abs_dEc_eV,abs_dEv_eV,
       round(abs(l.Eg_eV-r.Eg_eV),4) AS gap_difference_eV,
       round(abs(l.Eg_eV-r.Eg_eV)-abs_dEc_eV-abs_dEv_eV,4) AS residual_eV
FROM interface i JOIN material l ON l.host=i.left_host JOIN material r ON r.host=i.right_host;
