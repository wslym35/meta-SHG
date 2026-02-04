import sys, os

sys.path.append("/opt/lumerical/v241/api/python") 
sys.path.append(os.path.dirname(__file__)) 
import lumapi

import numpy as np
import matplotlib.pyplot as plt


def make_structure():

    simulation = lumapi.FDTD(hide = False) # whether or not to hide the GUI 
    
    simulation.addfdtd()
    #simulation.set("name", "FDTD")
    
# =============================================================================
#     simulation.addrect()
#     simulation.set("name", "sapp")
#     
#     simulation.addrect()
#     simulation.set("name", "GaN")
# =============================================================================
    
    configuration = (
        
        ("FDTD", ( 
                  ("dimension","2D"),
                  ("x", FDTD_x), ("x span", FDTD_x_span),
                  ("y min", FDTD_y_min), ("y max", FDTD_y_max),
                  #("z min", FDTD_z_min), ("z max", FDTD_z_max),
                  ("x min bc", "Bloch"), # NOT PERIODIC; off-normal plane waves requires Bloch 
                  ("y min bc", "PML"))),
        
# =============================================================================
#         ("sapp", ( 
#                   ("x", sapp_x), ("x span", sapp_x_span),
#                   ("z", sapp_z), ("z span", sapp_z_span),
#                   ("y min", sapp_y_min), ("y max", sapp_y_max),
#                   ("material", "Al2O3 - Palik"))),
#         
#         ("GaN", ( 
#                   ("x", GaN_x), ("x span", GaN_x_span),
#                   ("z", GaN_z), ("z span", GaN_z_span),
#                   ("y min", GaN_y_min), ("y max", GaN_y_max),
#                   ("material", "GaN - custom"))),
# =============================================================================
        
# =============================================================================
#         ("mesh", (("dx", mesh),
#                   ("dy", mesh),
#                   ("x", GaNx),
#                   ("y", GaNy),
#                   ("z", GaNz),
#                   ("z span", GaNzSpan),
#                   ("structure", "GaNfilm"),
#                   ("x span", span),
#                   ("y span", span))),
# =============================================================================
                  
    )
    
    for obj, parameters in configuration:
       for name, value in parameters:
           simulation.setnamed(obj, name, value)
    
    return simulation 

def pump_sim(simulation):
    
    simulation.addplane()
    simulation.set("name", "planewave")
    
    simulation.addprofile()
    simulation.set("name", "DFT") # DFT monitor in Lumerical
# =============================================================================
#     simulation.addtime()
#     simulation.set("name", "time_monitor")    
# =============================================================================

    simulation.addindex()
    simulation.set("name", "index_monitor")
    
    configuration = (
        ("planewave", ( 
                  ("x", planewave_x), ("y", planewave_y), ("z", planewave_z), 
                  ("x span", planewave_x_span), ("z span", planewave_z_span),  
                  ("angle theta", np.rad2deg(theta)),
                  ("amplitude", 1),
                  ("set time domain", True), ("pulse type", "standard"),
                  ("frequency", f), ("pulselength", 140e-15), ("offset", 210e-15), 
                  ("polarization angle", pol_angle[pol]))),
        
        ("DFT", ( 
                  ("monitor type","linear x"), 
                  ("x", monitors_x), ("x span", monitors_x_span),
                  ("z", monitors_z), 
                  ("y", QW_depth))),
        
        ("index_monitor", (
                  ("monitor type", "2D y-normal"),
                  ("x", monitors_x), ("x span", monitors_x_span),
                  ("z", monitors_z), ("z span", monitors_z_span),
                  ("y", QW_depth)))
        )
    
    for obj, parameters in configuration:
       for name, value in parameters:
           simulation.setnamed(obj, name, value)
    
    simulation.save("pump-sim")
    simulation.run() 
    
    # Is this the right monitor? Why are SHG fields so small, even when chi2=1? 
    (Ex, Ey, Ez) = (np.array(simulation.getdata("DFT", "Ex"))[:,0,0,0], 
                    np.array(simulation.getdata("DFT", "Ey"))[:,0,0,0], 
                    np.array(simulation.getdata("DFT", "Ez"))[:,0,0,0]) 
    x = np.array(simulation.getdata("DFT", "x"))[:,0]
    index = np.array(simulation.getdata("index_monitor", "index_z"))[:,0,0,0]
    
    return (Ex, Ey, Ez, index, x) 

def SHG_sim(simulation, E2_array, x):
    # SImulation: A lumapi.FDTD() object, probably the result of make_structure() 
    # E2_array: A NxNx3 numpy array of the SHG source field (axis=-1 switches it from 3xNxN to NxNx3)
    # x: a truple of values signifying the region over which E2 extends
    # f: the frequency of the E2 field 
    
# =============================================================================
#     simulation.putv('E2_array', E2_array)
#     simulation.putv('H2_array', np.zeros(np.shape(E2_array))) 
#     simulation.putv('x', x)
#     y, z = QW_depth, 0
#     simulation.putv('y', y)
#     simulation.putv('z', z)
#     simulation.putv('f', 2*f)
#     
#     simulation.eval("E2 = rectilineardataset(\"EM fields\",x,y,z);")
#     simulation.eval("E2.addparameter(\"f\",f);")
#     simulation.eval("E2.addattribute(\"E\",E2_array(:,1), E2_array(:,2), E2_array(:,3));")
#     # I need to check if setting H=0 is correct or not; it makes a big difference 
#     #simulation.eval("E2.addattribute(\"H\",H2_array(:,1), H2_array(:,2), H2_array(:,3));")
# =============================================================================
    
    for i in range(len(E2_array)):
        E2 = E2_array[i] 
        if np.abs(E2[0]) > 0: # x dipole
            simulation.adddipole()
            simulation.set("amplitude", np.abs(E2[0]))
            simulation.set("phase", np.rad2deg(np.angle(E2[0]))) 
            simulation.set("theta", 90)
            simulation.set("phi", 0)
            simulation.set("x", x[i]) 
            simulation.set("y", QW_depth)
            simulation.set("set time domain", True)
            simulation.set ("pulse type", "standard"), 
            simulation.set("frequency", f)#2*f) 
            'CHANGE THE ABOVE LINE BEFORE RUNNING FR FR' ########################
            simulation.set("pulselength", 140e-15) 
            simulation.set("offset", 210e-15)
        if np.abs(E2[1]) > 0: # y dipole
            simulation.adddipole()
            simulation.set("amplitude", np.abs(E2[1]))
            simulation.set("phase", np.rad2deg(np.angle(E2[1]))) 
            simulation.set("theta", 90)
            simulation.set("phi", 90)
            simulation.set("x", x[i]) 
            simulation.set("y", QW_depth)
            simulation.set("set time domain", True)
            simulation.set ("pulse type", "standard"), 
            simulation.set("frequency", f)#2*f) 
            simulation.set("pulselength", 140e-15)
            simulation.set("offset", 210e-15)
        if np.abs(E2[2]) > 0: # z dipole
            simulation.adddipole()
            simulation.set("amplitude", np.abs(E2[2]))
            simulation.set("phase", np.rad2deg(np.angle(E2[2]))) 
            simulation.set("theta", 0)
            simulation.set("phi", 0)
            simulation.set("x", x[i]) 
            simulation.set("y", QW_depth)
# =============================================================================
#             ##############################################
#             simulation.set("center wavelength", 1.08e-6) 
#             simulation.set("wavelength span", 0.0123e-6)
# =============================================================================
            simulation.set("set time domain", True)
            simulation.set ("pulse type", "standard"), 
            simulation.set("frequency", f)#2*f) 
            simulation.set("pulselength", 140e-15)
            simulation.set("offset", 210e-15)

# =============================================================================
#     simulation.addimportedsource()
#     simulation.eval("importdataset(E2);")
#     simulation.set("name", "SHG_source")
#     simulation.set("injection axis","y")
#     simulation.set("y", y)
#     simulation.set("direction","backward") # May not be neccessary or accurate if we set H = 0, but I think its fine
#     simulation.set("set time domain", True)
#     simulation.set ("pulse type", "standard"), 
#     simulation.set("frequency", 2*f) 
#     simulation.set("pulselength", 140e-15)
#     simulation.set("offset", 210e-15)
# =============================================================================
    
    simulation.addprofile()
    simulation.set("name", "DFT") # DFT monitor in Lumerical
    simulation.set("monitor type","linear x") 
    simulation.set("x", monitors_x)
    simulation.set("x span", monitors_x_span)
    simulation.set("y", -1/2*lam0)
    
    simulation.save("SHG-sim")
    simulation.run() 
    
    power = np.sum(simulation.getdata("DFT", "power")[2,0]) 
    # How to return polarized power? 
    
    return np.abs(power) 
# =============================================================================
#     # Full eval script to get the imported source
#     simulation.eval("E2 = rectilineardataset(\"EM Fields\", getresult(\"GaNDFT\", \"x\"), getresult(\"GaNDFT\", \"y\"), getresult(\"GaNDFT\", \"z\"));")
#     simulation.eval("chi1 = 5.3458;")
#     simulation.eval(f"Ex= getresult(\"GaNDFT\", \"Ex\");Ey= getresult(\"GaNDFT\", \"Ey\");Ez= getresult(\"GaNDFT\", \"Ez\");")
#     simulation.eval(f"E2x = (2 * {chi2} * Ez * Ex) / chi1; E2y = (2 * {chi2} * Ez * Ey) / chi1; E2z = ({chi2} * (Ex ^ 2 + Ey ^ 2) - {chi2} * Ez ^ 2) / chi1;")
#     simulation.eval("E2.addparameter(\"lambda\", 299792458/getresult(\"GaNDFT\", \"f\"), \"f\", getresult(\"GaNDFT\", \"f\"));")
#     simulation.eval("E2.addattribute(\"E\", E2x, E2y, E2z);")
#     
#     fdtd.switchtolayout()
#     fdtd.select("PlaneWave")
#     fdtd.delete()
# 
#     fdtd.adddftmonitor()
#     fdtd.set("name", "GaNDFT2")
# 
#     fdtd.eval(f"addimportedsource; importdataset(E2);set(\"name\", \"source2\");set(\"x\", {DFTx});set(\"y\", {DFTy});set(\"z\", {DFTz});set(\"injection axis\", \"z\");set(\"direction\", \"forward\");")
# 
#     configuration2 = (
#         ("GaNDFT2", (
#                     ("x", GaNDFTx2),
#                     ("y", GaNDFTy2),
#                     ("z", GaNDFTz2),
#                     ("x span", FDTDspan),
#                     ("y span", FDTDspan))),
#     )
# 
#     for obj, parameters in configuration2:
#        for k, v in parameters:
#            fdtd.setnamed(obj, k, v)
# 
#     fdtd.save("circle-test2")
#     fdtd.run()
# 
#     result = simulation.getresult("GaNDFT2", "power")
# =============================================================================


lam0 = 1.080e-6  # vacuum pump wavelength
k_pump = 0.15
theta = np.arcsin(k_pump/1.7542) # angle of plane wave in sapphire 
c = 299792458 
f = c/lam0 
chi1 = 1 # set to one in P(2w) equation, because we just want normalized results
chi2 = 1 
GaN_thickness = 1.8e-6
QW_depth = GaN_thickness / 2 # Measured from sapp/GaN interface 
period = 6*lam0 
pol_angle = {'s':90, 'p':0}

FDTD_x, FDTD_z = 0, 0
FDTD_x_span = period
FDTD_y_min = -lam0 
FDTD_y_max = lam0 + GaN_thickness 

sapp_x, sapp_z = 0, 0
sapp_x_span, sapp_z_span = 1.2*FDTD_x_span, 1*lam0 
sapp_y_max = 0
sapp_y_min = 1.2*FDTD_y_min  

GaN_x, GaN_z = 0, 0
GaN_x_span, GaN_z_span = 1.2*FDTD_x_span, 1*lam0 
GaN_y_min = 0
GaN_y_max = GaN_thickness # Larry's GaN thickness 

planewave_x, planewave_y, planewave_z = 0, -1/2*lam0, 0 
planewave_x_span, planewave_z_span = 1.2*FDTD_x_span, 1*lam0 

monitors_x, monitors_z = 0, 0
monitors_x_span, monitors_z_span = 1.2*FDTD_x_span, 1*lam0 

def full_sim(pol):
    
    # Run the pump sim 
    E1x, E1y, E1z, index, x = pump_sim(make_structure()) 

    # Use the equation: E_i(2w) = chi2_ijk/chi1_i * E_j(w) * E_k(w) 
    # Note the reference frame; y is normal to the interface 
    # Multiply by (index - 1) to make E2 = 0 in the etched region 
    E2x = E1x #chi2/chi2 * 2*E1x*E1y * (index-1)
    E2z = E1z #chi2/chi1 * 2*E1z*E1y * (index-1)
    E2y = E1y #(chi2/chi1 * (E1x**2 + E1z**2) + (-2*chi2)/chi1 * E1y**2) * (index-1) 

    # Run the SHG sim 
    SHG_out = SHG_sim(make_structure(), np.stack((E2x, E2y, E2z), axis=-1), x)
    #print(f"Parameters used: \n span: {span} \n GaNzSpan: {GaNzSpan} \n mesh: {mesh} \n Sapphire: {SapSpan} \n everything else: wv")
    #print("Power at 2nd monitor:", sim)
    return SHG_out 

# Check that these results match the Kolthammer calculations 
# No need to implement the analyzer yet, just check the ratio of sp to pp 

pol = 's'
print(pol + "-pump, SHG = " + str(full_sim(pol)))
pol = 'p'
print(pol + "-pump, SHG = " + str(full_sim(pol)))

